from flask import Flask, render_template, request, jsonify
import os
import pandas as pd
import google.generativeai as genai
import sqlite3
import uuid
from dotenv import load_dotenv
import matplotlib
matplotlib.use('Agg') # For headless environments
import matplotlib.pyplot as plt
import seaborn as sns
import json
import re

# Load environment variables (for our API key later)
load_dotenv()

# Configure Gemini
api_key = os.getenv("GEMINI_API_KEY")
if api_key and api_key != "your_api_key_here":
    genai.configure(api_key=api_key)
else:
    print("WARNING: GEMINI_API_KEY not set or invalid. Gemini integration will fail.")

app = Flask(__name__)

# Configure folders
UPLOAD_FOLDER = 'uploads'
IMAGE_FOLDER = os.path.join('static', 'images')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(IMAGE_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Database setup
DB_FILE = 'history.db'
def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                filename TEXT,
                sender TEXT,
                text TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
init_db()

@app.route('/')
def index():
    """Renders the main dashboard."""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handles CSV file uploads."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file and file.filename.endswith('.csv'):
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filepath)
        
        # Read the first few rows to give the user a preview
        df = pd.read_csv(filepath)
        columns = df.columns.tolist()
        preview = df.head(5).to_dict(orient='records')
        
        return jsonify({
            'message': 'File uploaded successfully',
            'filename': file.filename,
            'columns': columns,
            'preview': preview
        })
    
    return jsonify({'error': 'Invalid file type. Please upload a CSV.'}), 400

@app.route('/history', methods=['GET'])
def get_history():
    session_id = request.args.get('session_id')
    filename = request.args.get('filename')
    
    if not session_id or not filename:
        return jsonify([])
        
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "SELECT sender, text FROM messages WHERE session_id = ? AND filename = ? ORDER BY id ASC", 
            (session_id, filename)
        )
        messages = [dict(row) for row in cursor.fetchall()]
        
    return jsonify(messages)

@app.route('/export', methods=['GET'])
def export_history():
    session_id = request.args.get('session_id')
    filename = request.args.get('filename')
    
    if not session_id or not filename:
        return "Missing session_id or filename", 400
        
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "SELECT sender, text, timestamp FROM messages WHERE session_id = ? AND filename = ? ORDER BY id ASC", 
            (session_id, filename)
        )
        messages = cursor.fetchall()
        
    if not messages:
        return "No chat history found.", 404
        
    # Generate markdown content
    md_content = f"# InsightFlow AI - Chat Export\n\n**Dataset:** {filename}\n**Date:** {messages[0]['timestamp']}\n\n---\n\n"
    for msg in messages:
        md_content += f"### {msg['sender']} ({msg['timestamp']})\n{msg['text']}\n\n"
        
    # Create a temporary file to send
    import tempfile
    temp_path = os.path.join(app.config['UPLOAD_FOLDER'], f'export_{session_id}.md')
    with open(temp_path, 'w', encoding='utf-8') as f:
        f.write(md_content)
        
    from flask import send_file
    return send_file(temp_path, as_attachment=True, download_name=f'chat_export_{filename}.md')

@app.route('/chat', methods=['POST'])
def chat():
    """Handles chat messages and integrates with Gemini."""
    if not os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY") == "your_api_key_here":
        return jsonify({'error': 'Gemini API key is missing. Please add it to your .env file and restart the backend.'}), 500

    data = request.get_json()
    if not data or 'message' not in data or 'filename' not in data or 'session_id' not in data:
        return jsonify({'error': 'Invalid request. Message, filename, and session_id are required.'}), 400
        
    user_message = data['message']
    filename = data['filename']
    session_id = data['session_id']
    
    # Save user message to DB
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("INSERT INTO messages (session_id, filename, sender, text) VALUES (?, ?, ?, ?)",
                     (session_id, filename, 'You', user_message))

    
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found. Please upload the dataset again.'}), 404
        
    try:
        df = pd.read_csv(filepath)
        
        # Build context
        columns = df.columns.tolist()
        summary_stats = df.describe(include='all').to_string()
        sample_data = df.head(3).to_string()
        
        # Build a strict column list string for the prompt
        columns_str = ', '.join([f'"{c}"' for c in columns])
        
        prompt = f"""
You are an intelligent data analysis assistant called InsightFlow AI. 
The user has uploaded a dataset named '{filename}'.

The EXACT column names in this dataset are: {columns_str}

Here is a statistical summary of the data:
{summary_stats}

Here are the first 3 rows:
{sample_data}

The user asks: "{user_message}"

Based on the dataset information provided, please answer the user's question concisely and accurately.
Format your answer using markdown where appropriate (e.g., bullet points, bold text).

IF the user explicitly asks for a chart or graph (e.g., "plot", "graph", "chart", "visualize"), OR if you think a chart would perfectly answer their question, append a special JSON block at the very end of your response to define the chart.
The JSON block MUST be formatted exactly like this:
```json
{{
    "chart": {{
        "type": "bar",
        "x": "EXACT_COLUMN_NAME_FROM_LIST_ABOVE",
        "y": "EXACT_COLUMN_NAME_FROM_LIST_ABOVE",
        "title": "Title of the chart"
    }}
}}
```
CRITICAL: You MUST use column names EXACTLY as they appear in the list above — same capitalization, same spacing. Do NOT invent or guess column names. Only include valid column names. Ensure the json is enclosed in ```json ``` backticks.
"""
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content(prompt)
        ai_text = response.text
        
        # Check for chart json
        chart_json_match = re.search(r'```json\s*(\{.*"chart"\s*:.*?\})\s*```', ai_text, re.DOTALL)
        if chart_json_match:
            try:
                chart_data = json.loads(chart_json_match.group(1))['chart']
                ctype = chart_data.get('type', 'bar')
                cx = chart_data.get('x')
                cy = chart_data.get('y')
                ctitle = chart_data.get('title', 'Generated Chart')
                
                # --- Column Name Validation & Fuzzy Matching ---
                def resolve_column(col_name, df_columns):
                    """Find exact match first, then try case-insensitive match."""
                    if col_name is None:
                        return None
                    if col_name in df_columns:
                        return col_name  # Exact match
                    # Case-insensitive fallback
                    lower_map = {c.lower().strip(): c for c in df_columns}
                    return lower_map.get(col_name.lower().strip())  # Returns None if no match
                
                cx = resolve_column(cx, df.columns.tolist())
                cy = resolve_column(cy, df.columns.tolist())
                
                if cx is None and ctype != 'hist':
                    raise ValueError(f"Column '{chart_data.get('x')}' not found in dataset. Available columns: {df.columns.tolist()}")
                if cy is None and ctype in ('bar', 'scatter', 'line'):
                    raise ValueError(f"Column '{chart_data.get('y')}' not found in dataset. Available columns: {df.columns.tolist()}")
                # --- End Validation ---
                
                plt.figure(figsize=(8, 5))
                if ctype == 'bar' and cx and cy:
                    sns.barplot(data=df.head(20), x=cx, y=cy)  # Limit to 20 to avoid clutter
                elif ctype == 'scatter' and cx and cy:
                    sns.scatterplot(data=df, x=cx, y=cy)
                elif ctype == 'line' and cx and cy:
                    sns.lineplot(data=df, x=cx, y=cy)
                elif ctype == 'hist' and cx:
                    sns.histplot(data=df, x=cx, kde=True)
                
                plt.title(ctitle)
                plt.xticks(rotation=45)
                plt.tight_layout()
                
                chart_filename = f"chart_{uuid.uuid4().hex[:8]}.png"
                chart_path = os.path.join(IMAGE_FOLDER, chart_filename)
                plt.savefig(chart_path)
                plt.close()
                
                # Remove the JSON block from text and add image tag
                ai_text = ai_text.replace(chart_json_match.group(0), '')
                ai_text += f"\n<br><img src='/static/images/{chart_filename}' style='max-width: 100%; border-radius: 8px; margin-top: 10px;' />"
            except Exception as e:
                print("Chart generation error:", e)
                ai_text += f"\n\n*(Attempted to generate a chart but an error occurred: {str(e)})*"
        
        # Save AI response to DB
        with sqlite3.connect(DB_FILE) as conn:
            conn.execute("INSERT INTO messages (session_id, filename, sender, text) VALUES (?, ?, ?, ?)",
                         (session_id, filename, 'AI', ai_text))
        
        return jsonify({'response': ai_text})
        
    except Exception as e:
        return jsonify({'error': f"Failed to process query: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False, port=5000)
