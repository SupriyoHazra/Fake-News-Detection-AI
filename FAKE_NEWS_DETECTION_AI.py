
import feedparser
import random
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

import tkinter as tk
from tkinter import scrolledtext, filedialog, messagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

import threading, time, csv, os
from datetime import datetime
from docx import Document
import pickle
APP_VERSION = "v1.0"
print("⚠ This software is protected.")
print("Owner: Supriyo Hazra | Burdwan Model School | 2026")
print("Unauthorized copying or modification is discouraged.")



data = pd.read_csv("news.csv")  
X = data["text"]
y = data["label"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

vectorizer = TfidfVectorizer(stop_words="english", max_df=0.7)
X_train_vec = vectorizer.fit_transform(X_train)
X_test_vec = vectorizer.transform(X_test)

model = LogisticRegression(max_iter=1000, class_weight="balanced")
model.fit(X_train_vec, y_train)

acc = accuracy_score(y_test, model.predict(X_test_vec))
real_count = sum(y == 1)
fake_count = sum(y == 0)

SENSATIONAL_WORDS = ["shocking", "viral", "unbelievable", "breaking", "exposed"]


RSS_FEEDS = {

   
    "News": {
        
        "NDTV": "https://feeds.feedburner.com/ndtvnews-top-stories",
        "Times of India": "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
        "Hindustan Times": "https://www.hindustantimes.com/rss/topnews/rssfeed.xml",
        "Indian Express": "https://indianexpress.com/feed/",
        "The Hindu": "https://www.thehindu.com/news/feeder/default.rss",

       
        "BBC": "http://feeds.bbci.co.uk/news/rss.xml",
        "Reuters": "https://feeds.reuters.com/reuters/topNews",
        "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
        "CNN": "http://rss.cnn.com/rss/edition.rss",
        "The Guardian": "https://www.theguardian.com/world/rss"
    },

    
    "Tech": {
        "TechCrunch": "https://techcrunch.com/feed/",
        "Wired": "https://www.wired.com/feed/rss",
        "Science Daily": "https://www.sciencedaily.com/rss/top.xml"
    },

    
    "Politics": {
        "BBC Politics": "http://feeds.bbci.co.uk/news/politics/rss.xml",
        "Reuters Politics": "https://feeds.reuters.com/Reuters/PoliticsNews",
        "Indian Express Politics": "https://indianexpress.com/section/political-pulse/feed/",
        "The Hindu Politics": "https://www.thehindu.com/news/national/feeder/default.rss"
    }
}

rss_items = []
rss_index = 0
history = []
stats = {"REAL": 0, "FAKE": 0}
confidence_history = []
total_news = 0

new_labeled_count = 0
RETRAIN_THRESHOLD = 5

MODEL_FILE = "model.pkl"
VEC_FILE = "vectorizer.pkl"
if os.path.exists(MODEL_FILE) and os.path.exists(VEC_FILE):
    with open(MODEL_FILE, "rb") as f:
        model = pickle.load(f)
    with open(VEC_FILE, "rb") as f:
        vectorizer = pickle.load(f)
    print("✅ Saved model loaded")


def update_system_state():
    system_state_canvas.delete("all")

    dataset_size = len(pd.read_csv("news.csv"))
    strict = "ON" if strict_mode.get() else "OFF"

    
    if new_labeled_count > 0:
        learning_state = "AUTO-LEARNING"
        l_color = "#ffcc00"
    else:
        learning_state = "IDLE"
        l_color = "#00ff88"

    
    cold_start = "YES" if dataset_size < 200 else "NO"
    c_color = "#ff4444" if cold_start == "YES" else "#00ff88"

    system_state_canvas.create_text(
        160, 12,
        text="AI SYSTEM STATE",
        fill="#aaaaaa",
        font=("Segoe UI", 9, "bold")
    )

    system_state_canvas.create_text(
        10, 32,
        anchor="w",
        text=f"Dataset Size: {dataset_size}",
        fill="white",
        font=("Segoe UI", 9)
    )

    system_state_canvas.create_text(
        10, 48,
        anchor="w",
        text=f"Learning Mode: {learning_state}",
        fill=l_color,
        font=("Segoe UI", 9, "bold")
    )

    system_state_canvas.create_text(
        10, 64,
        anchor="w",
        text=f"Strict Mode: {strict}",
        fill="#ffcc00" if strict=="ON" else "#cccccc",
        font=("Segoe UI", 9)
    )

    system_state_canvas.create_text(
        200, 64,
        anchor="w",
        text=f"Cold Start: {cold_start}",
        fill=c_color,
        font=("Segoe UI", 9, "bold")
    )
def fetch_rss_news():
    global rss_items, rss_index

    if not rss_items:
        for category, sources in RSS_FEEDS.items():
            for source, url in sources.items():
                feed = feedparser.parse(url)
                for entry_item in feed.entries[:5]:
                    title = entry_item.title
                    link = entry_item.link if "link" in entry_item else "No link"
                    summary = entry_item.summary if "summary" in entry_item else ""
                    published = entry_item.published if "published" in entry_item else "No date"

                    text = (
                        f"[{category} | {source}]\n"
                        f"Title: {title}\n"
                        f"Summary: {summary}\n"
                        f"Published: {published}\n"
                        f"Link: {link}"
                    )
                    rss_items.append(text)

        random.shuffle(rss_items)  
        rss_index = 0

    if rss_index >= len(rss_items):
        messagebox.showinfo("RSS", "No more RSS news available.")
        return

    entry.delete("1.0", tk.END)
    entry.insert(tk.END, rss_items[rss_index])
    rss_index += 1
def confidence_text(conf):
    if conf >= 80:
        return "High confidence"
    elif conf >= 60:
        return "Medium confidence"
    else:
        return "Low confidence"
def get_uncertainty_reason(confidence, news, keywords):
    reasons = []

    if confidence < 60:
        reasons.append("Low prediction confidence")

    if len(news.split()) < 6:
        reasons.append("Text too short to analyze")

    if not keywords:
        reasons.append("No strong keywords detected")

    if len(news) < 30:
        reasons.append("Insufficient linguistic patterns")

    if len(data) < 200:
        reasons.append("Cold start: limited training data")

    return " | ".join(reasons) if reasons else "Model confidence borderline"


def auto_save(timestamp, label, confidence, news):
    
    csv_file = "auto_history.csv"
    file_exists = os.path.isfile(csv_file)

    with open(csv_file, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Time", "Prediction", "Confidence", "News Text"])
        writer.writerow([timestamp, label, f"{confidence:.1f}%", news])

   
    doc_file = "auto_history.docx"
    if os.path.exists(doc_file):
        doc = Document(doc_file)
    else:
        doc = Document()
        doc.add_heading("Fake News Detection – History Log", level=1)

    doc.add_paragraph(f"Time: {timestamp}")
    doc.add_paragraph(f"Prediction: {label}")
    doc.add_paragraph(f"Confidence: {confidence:.1f}%")
    doc.add_paragraph(f"News:\n{news}")
    doc.add_paragraph("-" * 40)

    doc.save(doc_file)



def beep_real():
    root.bell()  

def beep_fake():
    root.bell()
    root.after(400, root.bell)
    root.after(400, root.bell)  


def append_to_csv(news_text, pred_label):
    csv_file = "news.csv"
    if not os.path.exists(csv_file):
        df = pd.DataFrame(columns=["text", "label"])
        df.to_csv(csv_file, index=False, encoding="utf-8")

    df = pd.read_csv(csv_file)
    df = pd.concat([df, pd.DataFrame({"text": [news_text], "label": [pred_label]})], ignore_index=True)
    df.to_csv(csv_file, index=False, encoding="utf-8")


def check_news(event=None):
    global total_news, new_labeled_count

    news = entry.get("1.0", tk.END).strip()
    if not news:
        result_label.config(text="Please enter news text", fg="orange")
        return

    
    vec = vectorizer.transform([news])
    probs = model.predict_proba(vec)[0]
    confidence = max(probs) * 100
    penalty = len([w for w in SENSATIONAL_WORDS if w in news.lower()]) * 5
    confidence = max(confidence - penalty, 40)
    pred = model.predict(vec)[0]
    draw_model_health(confidence, acc)
    draw_top_accuracy()
    update_system_state()

    keywords = []
    tfidf = vec.toarray()[0]
    feature_names = vectorizer.get_feature_names_out()
    top_idx = tfidf.argsort()[-5:][::-1]
    keywords = [feature_names[i] for i in top_idx if tfidf[i] > 0]

    if strict_mode.get() and confidence < 60:
        reason = get_uncertainty_reason(confidence, news, keywords)

        result_label.config(
            text=f"⚠ UNCERTAIN\nReason: {reason}",
            fg="orange"
        )

        mark_real_btn.config(state="normal")
        mark_fake_btn.config(state="normal")
        draw_gauge(int(confidence), pred)
        return
    else:
        mark_real_btn.config(state="disabled")
        mark_fake_btn.config(state="disabled")
    
    animate_gauge(int(confidence), pred)

    
    tfidf = vec.toarray()[0]
    feature_names = vectorizer.get_feature_names_out()
    top_idx = tfidf.argsort()[-5:][::-1]
    keywords = [feature_names[i] for i in top_idx if tfidf[i] > 0]

    sensational_found = [w for w in SENSATIONAL_WORDS if w in news.lower()]
    explain = "Prediction based on linguistic patterns and keyword relevance."

    keywords_text.set(
        f"Keywords: {', '.join(keywords)}\n"
        f"{explain}\n"
        f"Sensational terms: {', '.join(sensational_found) if sensational_found else 'None'}"
    )

    conf_text = confidence_text(confidence)
    timestamp = datetime.now().strftime("[%I:%M %p]")

    
    if pred == 1:
        result_label.config(
            text=f"✔ REAL NEWS ({confidence:.1f}%) – {conf_text}",
            fg="green"
        )
        stats["REAL"] += 1
        beep_real()
        color = "green"
    else:
        result_label.config(
            text=f"✖ FAKE NEWS ({confidence:.1f}%) – {conf_text}",
            fg="red"
        )
        stats["FAKE"] += 1
        beep_fake()
        color = "red"

    total_news += 1
    total_label.config(text=f"Total Checked: {total_news}")

    
    history.append((f"{timestamp} → {'REAL' if pred==1 else 'FAKE'} | Confidence: {confidence:.1f}% (Auto)\nNews: {news}", color))
    update_history()
    update_charts(confidence)

    
    auto_save(timestamp, 'REAL' if pred==1 else 'FAKE', confidence, news)

    
    csv_file = "news.csv"
    if not os.path.exists(csv_file):
        df = pd.DataFrame(columns=["text", "label"])
        df.to_csv(csv_file, index=False, encoding="utf-8")
    df = pd.read_csv(csv_file)
    df = pd.concat([df, pd.DataFrame({"text":[news], "label":[pred]})], ignore_index=True)
    df.to_csv(csv_file, index=False, encoding="utf-8")

    
    new_labeled_count += 1
    if new_labeled_count >= RETRAIN_THRESHOLD:
        new_labeled_count = 0
        threading.Thread(target=retrain_model, daemon=True).start()
def mark_real():
    save_manual_label(1)

def mark_fake():
    save_manual_label(0)

def save_manual_label(label):
    news = entry.get("1.0", tk.END).strip()
    if not news: return
    timestamp = datetime.now().strftime("[%I:%M %p]")

    
    with open("news.csv", "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([news, label])

   
    threading.Thread(target=retrain_model, daemon=True).start()

    messagebox.showinfo("Manual Label", f"News marked as {'REAL' if label==1 else 'FAKE'} and model updated.")

def retrain_model():
    global model, vectorizer, acc
    data = pd.read_csv("news.csv")
    X = data["text"]
    y = data["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    vectorizer = TfidfVectorizer(stop_words="english", max_df=0.7)
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    model = LogisticRegression(max_iter=1000, class_weight="balanced")
    model.fit(X_train_vec, y_train)

    acc = accuracy_score(y_test, model.predict(X_test_vec))

    
    with open(MODEL_FILE, "wb") as f:
        pickle.dump(model, f)
    with open(VEC_FILE, "wb") as f:
        pickle.dump(vectorizer, f)

    print(f"Model retrained and saved. Accuracy: {acc*100:.2f}%")

def animate_gauge(target, pred, current=0):
    if current > target:
        return
    draw_gauge(current, pred)
    root.after(8, animate_gauge, target, pred, current+1)
def draw_gauge(value, pred):
    gauge_canvas.delete("all")

    
    gauge_canvas.create_oval(10, 10, 150, 150, outline="#cccccc", width=10)

    
    if value >= 80:
        color = "#00ff88" if pred == 1 else "#ff4444"   
    elif value >= 60:
        color = "#ffcc00"                             
    else:
        color = "#ff4444"                              

    gauge_canvas.create_arc(
        10, 10, 150, 150,
        start=90,
        extent=-3.6 * value,
        width=10,
        outline=color,
        style="arc"
    )

    gauge_canvas.create_text(
        80, 80,
        text=f"{value:.0f}%",
        font=("Segoe UI", 14, "bold"),
        fill=color
    )

def clear_entry(event=None):
    entry.delete("1.0", tk.END)
    keywords_text.set("")
    result_label.config(text="")
    draw_gauge(0, 1)

def reset_all():
    global history, stats, confidence_history, total_news
    history.clear()
    stats = {"REAL": 0, "FAKE": 0}
    confidence_history.clear()
    total_news = 0
    total_label.config(text="Total Checked: 0")
    update_history()
    update_charts(0)
    draw_gauge(0,1)

def update_history():
    history_box.config(state="normal")
    history_box.delete("1.0", tk.END)
    
    for i, (text, color) in enumerate(history[-20:]):
        tag_name = f"{color}_{i}"  
        history_box.insert(tk.END, text + "\n", tag_name)
        history_box.tag_config(tag_name, foreground=color)
    
    history_box.config(state="disabled")
def export_history(event=None):
    if not history:
        messagebox.showwarning("Export","No history to export")
        return

    path = filedialog.asksaveasfilename(defaultextension=".csv")
    if not path: 
        return

    
    with open(path,"w",newline="",encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Time", "Prediction", "Confidence", "News Text"])
        for record, _ in history:
            
            lines = record.split("\n")
            time_label_conf = lines[0]  
            news_text = lines[1].replace("News: ","") if len(lines) > 1 else ""
            
            try:
                time_part, rest = time_label_conf.split("→")
                label_part, conf_part = rest.split("|")
                timestamp = time_part.strip()
                label = label_part.strip()
                confidence = conf_part.replace("Confidence:","").strip()
            except:
                timestamp = ""
                label = ""
                confidence = ""
            writer.writerow([timestamp, label, confidence, news_text])

    messagebox.showinfo("Export","History exported successfully")

def update_charts(conf):
    confidence_history.append(conf)
    if len(confidence_history) > 30:
        confidence_history.pop(0)

    
    bar_ax.clear()
    bar_ax.bar(stats.keys(), stats.values(), color=["green", "red"])
    bar_ax.set_title("Real vs Fake")
    bar_canvas.draw()

    
    pie_ax.clear()
    total = stats["REAL"] + stats["FAKE"]

    if total == 0:
        pie_ax.text(0.5, 0.5, "No data yet",
                    ha="center", va="center",
                    fontsize=10, color="gray")
    else:
        pie_ax.pie(
            [stats["REAL"], stats["FAKE"]],
            labels=["REAL", "FAKE"],
            autopct="%1.1f%%",
            startangle=90
        )

    pie_canvas.draw()

    
    line_ax.clear()
    if confidence_history:
        line_ax.plot(confidence_history)
    line_ax.set_title("Confidence Trend")
    line_canvas.draw()
def draw_explainability_bar(confidence, label, keywords):
    explain_canvas.delete("all")

    if confidence >= 80:
        color = "#00ff88"
    elif confidence >= 60:
        color = "#ffcc00"
    else:
        color = "#ff4444"

    
    explain_canvas.create_rectangle(10,10,310,30, fill="#222222", outline="")

    
    width = int(3 * confidence)
    explain_canvas.create_rectangle(10,10,10+width,30, fill=color, outline="")

    explain_canvas.create_text(
        160,20,
        text=f"{label} | {confidence:.1f}%",
        fill="white",
        font=("Segoe UI",9,"bold")
    )

    explain_canvas.create_text(
        160,42,
        text="Key factors: " + ", ".join(keywords[:5]),
        fill="#aaaaaa",
        font=("Segoe UI",8)
    )
def draw_model_health(confidence, accuracy):
    health_canvas.delete("all")

    
    if confidence >= 75 and accuracy >= 0.85:
        status = "HEALTHY"
        color = "#00ff88"
        note = "Model confident & stable"
    elif confidence >= 55:
        status = "MODERATE"
        color = "#ffcc00"
        note = "Prediction uncertainty detected"
    else:
        status = "UNSTABLE"
        color = "#ff4444"
        note = "Low confidence – verify manually"

    
    health_canvas.create_text(
        160,15,
        text="MODEL HEALTH STATUS",
        fill="#aaaaaa",
        font=("Segoe UI",9,"bold")
    )

    
    health_canvas.create_text(
        160,35,
        text=status,
        fill=color,
        font=("Segoe UI",14,"bold")
    )

    
    health_canvas.create_text(
        160,55,
        text=note,
        fill="#cccccc",
        font=("Segoe UI",8)
    )
def blink_live():
    current = live_label.cget("fg")
    live_label.config(fg="#00aa55" if current == "#e9ecef" else "#e9ecef")
    root.after(600, blink_live)
def draw_top_accuracy():
    acc_canvas.delete("all")

    accuracy = acc * 100

    
    if len(confidence_history) > 1:
        prev = confidence_history[-2]
        diff = accuracy - prev
    else:
        diff = 0

    if diff > 0.3:
        trend = "↑ IMPROVING"
        color = "#00cc66"
    elif diff < -0.3:
        trend = "↓ DECLINING"
        color = "#ff4444"
    else:
        trend = "→ STABLE"
        color = "#ffcc00"

    
    acc_canvas.create_rectangle(8, 6, 260, 18, fill="#dddddd", outline="")

   
    fill_w = int((accuracy / 100) * 252)
    acc_canvas.create_rectangle(8, 6, 8 + fill_w, 18, fill=color, outline="")

   
    acc_canvas.create_text(
        8, 26,
        anchor="w",
        text=f"Accuracy: {accuracy:.2f}%   {trend}",
        font=("Segoe UI", 9, "bold"),
        fill=color
    )
   

root = tk.Tk()
root.title(f"Fake News Detection AI – Ultimate+ {APP_VERSION} | © Supriyo Hazra")
root.configure(bg="#e9ecef")


top_frame = tk.Frame(root, bg="#e9ecef")
top_frame.pack(side="top", fill="x", pady=6)


tk.Label(top_frame, text="Fake News Detection AI", font=("Segoe UI", 20, "bold"),
         bg="#e9ecef", fg="#0d3b66").pack()
info = f"Model: Logistic Regression | Vectorizer: TF-IDF | Dataset: {len(data)} articles | Real: {real_count} | Fake: {fake_count}"
tk.Label(top_frame, text=info, font=("Segoe UI", 9), bg="#e9ecef").pack(pady=(0,6))


status_frame = tk.Frame(top_frame, bg="#e9ecef")
status_frame.pack(fill="x")


status_panel = tk.Frame(status_frame, bg="#0f0f0f", bd=1, relief="ridge")
status_panel.pack(side="left", padx=10)

acc_canvas = tk.Canvas(status_panel, width=280, height=36, bg="#0f0f0f", highlightthickness=0)
acc_canvas.pack(side="top", padx=4, pady=4)
live_label = tk.Label(status_panel, text="● LIVE UPDATE", fg="#00aa55", bg="#0f0f0f",
                      font=("Segoe UI", 9, "bold"))
live_label.pack(side="top", padx=4, pady=(0,4))


system_state_canvas = tk.Canvas(status_frame, width=320, height=90, bg="#0f0f0f",
                                highlightthickness=1, highlightbackground="#444")
system_state_canvas.pack(side="right", padx=10)


entry = tk.Text(root,height=4,font=("Segoe UI",11))
entry.pack(fill="x", padx=12, pady=6)

tk.Label(root,
         text="ℹ RSS headlines are fetched from multiple public news sources. Predictions are based on language patterns, not on the credibility of the source.",
         bg="#e9ecef", fg="gray", font=("Segoe UI", 9)).pack(pady=(0,6))


strict_mode = tk.BooleanVar()
tk.Checkbutton(root,text="Use strict prediction (high confidence only)",variable=strict_mode,bg="#e9ecef").pack()


btn_frame = tk.Frame(root, bg="#e9ecef")
btn_frame.pack(fill="x", padx=12, pady=4)

BTN = "#001f4d"
BTN_HOVER = "#003366"
btn_style = dict(bg=BTN, fg="white", font=("Segoe UI", 10, "bold"),
                 relief="flat", activebackground=BTN_HOVER, activeforeground="white",
                 bd=0, highlightthickness=0, padx=10, pady=6)
def on_enter(e): e.widget['background'] = BTN_HOVER
def on_leave(e): e.widget['background'] = BTN


buttons = {"Check": check_news, "Clear": clear_entry, "Fetch RSS News": fetch_rss_news,
           "Export": export_history, "Reset": reset_all}
for text, cmd in buttons.items():
    btn = tk.Button(btn_frame, text=text, command=cmd, **btn_style)
    btn.pack(side="left", expand=True, fill="x", padx=4)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)


mark_real_btn = tk.Button(btn_frame, text="Mark as REAL", command=mark_real, state="disabled", **btn_style)
mark_real_btn.pack(side="left", expand=True, fill="x", padx=4)
mark_real_btn.bind("<Enter>", on_enter); mark_real_btn.bind("<Leave>", on_leave)

mark_fake_btn = tk.Button(btn_frame, text="Mark as FAKE", command=mark_fake, state="disabled", **btn_style)
mark_fake_btn.pack(side="left", expand=True, fill="x", padx=4)
mark_fake_btn.bind("<Enter>", on_enter); mark_fake_btn.bind("<Leave>", on_leave)


mid = tk.Frame(root, bg="#e9ecef")
mid.pack(fill="both", expand=True, padx=12,pady=6)

left = tk.Frame(mid,bg="white")
left.pack(side="left", fill="both", expand=True, padx=6)

right = tk.Frame(mid,bg="white")
right.pack(side="right", fill="both", expand=True, padx=6)


health_canvas = tk.Canvas(left, width=320, height=70, bg="#0f0f0f", highlightthickness=1, highlightbackground="#444")
health_canvas.pack(pady=6)


gauge_canvas = tk.Canvas(left,width=160,height=160,bg="white",highlightthickness=0)
gauge_canvas.pack(pady=6)


result_label = tk.Label(left,font=("Segoe UI",13,"bold"),bg="white")
result_label.pack()


keywords_text = tk.StringVar()
tk.Label(left,textvariable=keywords_text,bg="white",wraplength=400,justify="left").pack()


total_label = tk.Label(left,text="Total Checked: 0", bg="white")
total_label.pack(pady=4)


history_box = scrolledtext.ScrolledText(left,height=10,state="disabled")
history_box.pack(fill="both",expand=True, pady=4)


fig1, bar_ax = plt.subplots(figsize=(4,2))
bar_canvas = FigureCanvasTkAgg(fig1,right)
bar_canvas.get_tk_widget().pack()
fig2, pie_ax = plt.subplots(figsize=(4,2.1))
pie_canvas = FigureCanvasTkAgg(fig2,right)
pie_canvas.get_tk_widget().pack()
fig3, line_ax = plt.subplots(figsize=(5,2))
line_canvas = FigureCanvasTkAgg(fig3,right)
line_canvas.get_tk_widget().pack()


tk.Label(root,text="⚠ This system provides AI-based assistance and does not guarantee factual correctness.",
         bg="#e9ecef",fg="gray").pack(pady=4)
footer = tk.Label(root, text="🔒 Developed by Supriyo Hazra | Class 12 | Burdwan Model School  © 2026",
                  bg="#e9ecef", fg="#555555", font=("Segoe UI", 9, "bold"))
footer.pack(side="bottom", fill="x", pady=4)


draw_gauge(0,1)
update_system_state()
blink_live()

root.bind("<Control-Return>", check_news)   
root.bind("<Control-l>", clear_entry)      
root.bind("<Control-e>", export_history)  
root.bind("<Control-r>", reset_all)         
root.mainloop()
