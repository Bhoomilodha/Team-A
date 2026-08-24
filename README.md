# ⚙️ AI-Powered Predictive Maintenance Dashboard

An interactive Streamlit application for predictive maintenance using the AI4I Predictive Maintenance Dataset. The dashboard enables machine health monitoring, exploratory data analysis, machine inspection, and AI-generated maintenance recommendations powered by Ollama with Llama 3.2.

---

## 🚀 Features

- 📊 Interactive Dashboard
- 📈 Exploratory Data Analysis (EDA)
- 🔍 Machine Explorer
- 🤖 AI Maintenance Assistant
- 📥 Download AI-generated maintenance reports

---

## 🛠️ Tech Stack

- Python
- Streamlit
- Pandas
- Plotly
- Ollama
- Llama 3.2

---

## 📂 Project Structure

```
Predictive_Maintenance_Dashboard/
│
├── app.py
├── dataset.csv
├── requirements.txt
├── README.md
│
├── pages/
│   ├── 1_Dashboard.py
│   ├── 2_EDA.py
│   ├── 3_Machine_Explorer.py
│   └── 4_AI_Maintenance.py
│
├── utils/
│   ├── data_loader.py
│   ├── helper.py
│   ├── charts.py
│   ├── maintenance.py
│   └── ai_prompt.py
│
└── assets/
```

---

## 📊 Dataset Features

- UDI
- Product ID
- Type
- Air Temperature [K]
- Process Temperature [K]
- Rotational Speed [rpm]
- Torque [Nm]
- Tool Wear [min]
- Machine Failure
- TWF
- HDF
- PWF
- OSF
- RNF

---

## ▶️ Installation

Clone the repository:

```bash
git clone <repository-url>
cd Predictive_Maintenance_Dashboard
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Install Ollama and pull the model:

```bash
ollama pull llama3.2
```

Run the application:

```bash
streamlit run app.py
```

---

## 🤖 AI Maintenance Assistant

The application uses **Ollama** with **Llama 3.2** to generate detailed maintenance reports based on real-time machine sensor values.

---

## 📜 License

This project is developed for educational and portfolio purposes.