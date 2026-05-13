# 🌊 Insight Flow AI

Insight Flow AI is a premium data analysis platform that combines the power of **Google Gemini** with **Pandas** and **Matplotlib** to turn your raw CSV data into meaningful insights and beautiful visualizations through a natural chat interface.

![Insight Flow Demo](static/images/demo_hero.png) <!-- Note: You can replace this with a real screenshot later -->

## ✨ Features

- 📤 **Smart File Upload**: Upload CSV datasets and start analyzing them instantly.
- 💬 **AI-Powered Chat**: Ask questions about your data in plain English.
- 📊 **Automated Visualizations**: Automatically generates charts (Bar, Line, Scatter, etc.) based on the analysis.
- 🧠 **Deep Context**: Powered by Google Gemini for sophisticated data interpretation.
- 📜 **Chat History**: Persistent session management using SQLite to keep track of your analysis.
- 🎨 **Modern UI**: A sleek, responsive interface built with modern CSS and glassmorphism effects.

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- A Google Gemini API Key ([Get one here](https://aistudio.google.com/app/apikey))

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/adiTEAAA/insight-flow-ai.git
   cd insight-flow-ai
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv .venv
   source .venv/bin/scripts/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure your environment:**
   Create a `.env` file in the root directory:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

### Running the App

```bash
python app.py
```
The application will be available at `http://127.0.0.1:5000`.

## 🛠️ Tech Stack

- **Backend**: Flask (Python)
- **AI Engine**: Google Gemini Pro
- **Data Analysis**: Pandas, NumPy
- **Visualization**: Matplotlib, Seaborn
- **Database**: SQLite3
- **Frontend**: HTML5, Vanilla CSS, JavaScript

## 📁 Project Structure

```text
insight_flow_ai/
├── app.py              # Main Flask application & AI logic
├── requirements.txt    # Project dependencies
├── .env                # Environment variables (API Keys)
├── history.db          # Chat history database
├── static/
│   ├── css/            # UI Styling
│   ├── js/             # Frontend logic
│   └── images/         # Generated charts
├── templates/
│   └── index.html      # Main application UI
└── uploads/            # Uploaded datasets
```

## 🤝 Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.

## 📄 License

This project is licensed under the MIT License.
