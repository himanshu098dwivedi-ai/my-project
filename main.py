import cv2
import os
import shutil
import numpy as np
import tkinter as tk
import pandas as pd
from datetime import datetime
from tkinter import simpledialog, messagebox, ttk
from sklearn.metrics.pairwise import cosine_similarity
from face_recognition_tf import get_face_analysis
from attendance import mark_attendance
from login_page import LoginWindow

# --- Configuration ---
DATASET_DIR = "dataset/students"
EMBEDDINGS_FILE = "embeddings/students.npy"
THRESHOLD = 0.80
ATTENDANCE_FILE = "attendance.csv"
STUDENTS_FILE = "students.csv"

# Current user info
current_user = {"username": "", "role": "", "full_name": ""}

# Ensure directories exist
os.makedirs("embeddings", exist_ok=True)
os.makedirs(DATASET_DIR, exist_ok=True)

# Create students file if not exists
if not os.path.exists(STUDENTS_FILE):
    pd.DataFrame(columns=["StudentID", "Name", "Email", "Department"]).to_csv(STUDENTS_FILE, index=False)

# --- Helper Functions for Display & Logic ---

def normalize_vector(embedding):
    """Normalizes the vector as per the InsightFace example."""
    norm = np.linalg.norm(embedding)
    if norm == 0:
        return embedding
    return embedding / norm

def load_todays_attendance():
    """
    Reads the CSV file and loads today's existing records into memory.
    Returns a dictionary: { 'Name': '08:30:00' }
    """
    cache = {}
    if not os.path.exists(ATTENDANCE_FILE):
        return cache

    try:
        df = pd.read_csv(ATTENDANCE_FILE)
        today_str = datetime.now().strftime("%Y-%m-%d")
        
        # Filter for rows where Date matches today
        if not df.empty and "Date" in df.columns:
            todays_records = df[df["Date"] == today_str]
            for index, row in todays_records.iterrows():
                cache[row["Name"]] = str(row["Time"])
                
        print(f"Loaded {len(cache)} existing records for today.")
    except Exception as e:
        print(f"Warning: Could not load existing attendance: {e}")
        
    return cache

def draw_hud(img, bbox, name, score, time_marked, is_new):
    """
    Draws a professional info box (HUD) around the face.
    """
    x1, y1, x2, y2 = bbox
    
    # Color: Bright Green if new, Darker Green if already marked
    color_bg = (0, 200, 0) if is_new else (0, 120, 0)
    color_text = (255, 255, 255)
    
    # Draw Bounding Box
    cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
    
    # Prepare Text Labels
    label_name = f"{name.upper()} ({int(score*100)}%)"
    label_time = f"Marked: {time_marked}"
    
    # Calculate Text Size
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.6
    thick = 1
    (w1, h1), _ = cv2.getTextSize(label_name, font, scale, thick)
    (w2, h2), _ = cv2.getTextSize(label_time, font, scale, thick)
    
    box_w = max(w1, w2) + 20
    box_h = h1 + h2 + 25
    
    # Draw Background Rectangle (Above Face)
    # Ensure it stays on screen (y > 0)
    start_y = max(y1 - box_h, 0)
    cv2.rectangle(img, (x1, start_y), (x1 + box_w, y1), color_bg, -1)
    
    # Put Text
    cv2.putText(img, label_name, (x1 + 10, y1 - h2 - 15), font, scale, color_text, thick+1)
    cv2.putText(img, label_time, (x1 + 10, y1 - 10), font, scale, color_text, thick)

# --- Core Logic Functions ---

def register_student_logic(student_id, name, email, department):
    """
    Captures images for a specific student and saves details.
    """
    name_lower = name.strip().lower()
    student_dir = os.path.join(DATASET_DIR, name_lower)
    if os.path.exists(student_dir):
        shutil.rmtree(student_dir)
    os.makedirs(student_dir, exist_ok=True)

    # Save student details to CSV
    df = pd.read_csv(STUDENTS_FILE)
    if student_id in df["StudentID"].values:
        messagebox.showwarning("Warning", "Student ID already exists!")
        return False
    
    new_student = pd.DataFrame([[student_id, name, email, department]], 
                                columns=["StudentID", "Name", "Email", "Department"])
    df = pd.concat([df, new_student], ignore_index=True)
    df.to_csv(STUDENTS_FILE, index=False)

    cap = cv2.VideoCapture(0)
    count = 0
    
    if not cap.isOpened():
        messagebox.showerror("Error", "Could not open webcam.")
        return False

    print(f"--- REGISTRATION FOR {name} ---")
    
    while count < 5:
        ret, frame = cap.read()
        if not ret: break
        
        frame = cv2.flip(frame, 1)
        face_obj = get_face_analysis(frame)
        
        if face_obj is not None:
            x1, y1, x2, y2 = map(int, face_obj.bbox)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        
        cv2.putText(frame, f"Registering: {name}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        cv2.putText(frame, f"Captured: {count}/5 (Press SPACE)", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        cv2.imshow("Register Student", frame)

        if cv2.waitKey(1) & 0xFF == 32:
            if face_obj is not None:
                img_path = f"{student_dir}/img{count}.jpg"
                cv2.imwrite(img_path, frame)
                print(f"Captured {count+1}/5")
                count += 1
            else:
                print("No face detected!")

    cap.release()
    cv2.destroyAllWindows()
    messagebox.showinfo("Success", f"Registration completed for {name}.")
    return True

def build_embeddings_logic():
    """
    Processes the dataset and rebuilds the embeddings file.
    """
    database = {}

    if not os.path.exists(DATASET_DIR):
        messagebox.showwarning("Warning", "No dataset found.")
        return

    student_names = os.listdir(DATASET_DIR)
    if not student_names:
        messagebox.showwarning("Warning", "No students found in dataset.")
        return

    for name in student_names:
        student_path = os.path.join(DATASET_DIR, name)
        if not os.path.isdir(student_path): continue
            
        embeddings = []
        for img_name in os.listdir(student_path):
            img_path = os.path.join(student_path, img_name)
            img = cv2.imread(img_path)
            if img is None: continue

            face_obj = get_face_analysis(img)

            if face_obj is not None:
                norm_emb = normalize_vector(face_obj.embedding)
                embeddings.append(norm_emb)

        if embeddings:
            avg_emb = np.mean(embeddings, axis=0)
            database[name] = normalize_vector(avg_emb)
            print(f"Registered: {name} ({len(embeddings)} samples)")

    np.save(EMBEDDINGS_FILE, database)
    messagebox.showinfo("Success", "Database built successfully!")

def recognize_attendance_logic():
    """
    Runs the live recognition loop with Smart Attendance (auto-mark at 80%+).
    """
    if not os.path.exists(EMBEDDINGS_FILE):
        messagebox.showerror("Error", "No database found. Please build embeddings first.")
        return

    database = np.load(EMBEDDINGS_FILE, allow_pickle=True).item()
    attendance_cache = load_todays_attendance()

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        messagebox.showerror("Error", "Could not open webcam.")
        return

    print("--- SMART ATTENDANCE STARTED (80%+ Required) ---")
    attendance_marked = False
    marked_student = ""

    while True:
        ret, frame = cap.read()
        if not ret: break
        
        frame = cv2.flip(frame, 1)
        face_obj = get_face_analysis(frame)

        if face_obj is not None and not attendance_marked:
            curr_emb = normalize_vector(face_obj.embedding)
            
            best_score = 0
            best_match = "Unknown"
            
            for name, db_emb in database.items():
                score = cosine_similarity([curr_emb], [db_emb])[0][0]
                if score > best_score:
                    best_score = score
                    best_match = name
            
            bbox = map(int, face_obj.bbox)
            x1, y1, x2, y2 = bbox
            
            if best_score >= THRESHOLD:
                if best_match not in attendance_cache:
                    mark_attendance(best_match)
                    current_time = datetime.now().strftime("%H:%M:%S")
                    attendance_cache[best_match] = current_time
                    attendance_marked = True
                    marked_student = best_match
                    
                    # Show success display with countdown
                    for i in range(3, 0, -1):
                        display_frame = frame.copy()
                        cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 255, 0), 4)
                        cv2.putText(display_frame, f"ATTENDANCE MARKED!", 
                                   (x1 - 50, y1 - 60), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
                        cv2.putText(display_frame, f"{best_match.upper()}", 
                                   (x1 - 30, y1 - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                        cv2.putText(display_frame, f"Confidence: {int(best_score*100)}%", 
                                   (x1 - 30, y2 + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 0), 2)
                        cv2.putText(display_frame, f"Closing in {i}...", 
                                   (x1 - 30, y2 + 80), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
                        cv2.imshow("Attendance System", display_frame)
                        cv2.waitKey(1000)
                    
                    cap.release()
                    cv2.destroyAllWindows()
                    messagebox.showinfo("Success", f"Attendance marked for {best_match}!\n\nTime: {current_time}")
                    return
                else:
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 200, 0), 3)
                    cv2.putText(frame, f"ALREADY MARKED!", 
                               (x1 - 30, y1 - 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 0), 2)
                    cv2.putText(frame, f"{best_match.upper()}", 
                               (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 200, 0), 2)
                    cv2.imshow("Attendance System", frame)
                    cv2.waitKey(2000)
                    cap.release()
                    cv2.destroyAllWindows()
                    messagebox.showinfo("Already Marked", f"{best_match} was already marked today.\n\nTime: {attendance_cache[best_match]}")
                    return
            else:
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                cv2.putText(frame, f"Low Confidence: {int(best_score*100)}%", 
                           (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        if attendance_marked:
            break
            
        cv2.putText(frame, "Smart Attendance - 80%+ Required", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.putText(frame, "Press 'Q' to Exit", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        cv2.imshow("Attendance System", frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

# --- Tkinter GUI ---

class StudentRegistrationForm:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Student Registration")
        self.window.geometry("450x400")
        self.window.configure(bg='#16213e')
        self.window.grab_set()
        
        title = tk.Label(self.window, text="Register New Student", 
                        font=("Segoe UI", 18, "bold"), bg='#16213e', fg='white')
        title.pack(pady=20)
        
        form_frame = tk.Frame(self.window, bg='#16213e')
        form_frame.pack(pady=10)
        
        self.entries = {}
        fields = [("Student ID:", "student_id"), ("Full Name:", "name"), 
                  ("Email:", "email"), ("Department:", "department")]
        
        for i, (label, key) in enumerate(fields):
            tk.Label(form_frame, text=label, font=("Segoe UI", 11), 
                    bg='#16213e', fg='#cccccc').grid(row=i, column=0, sticky="w", pady=10, padx=10)
            entry = tk.Entry(form_frame, font=("Segoe UI", 11), width=25, bg='#1a1a2e', fg='white', bd=0)
            entry.grid(row=i, column=1, pady=10, padx=10, ipady=5)
            self.entries[key] = entry
        
        btn_frame = tk.Frame(self.window, bg='#16213e')
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="Register Student", font=("Segoe UI", 11, "bold"),
                 bg='#0078D4', fg='white', width=15, height=2, bd=0,
                 command=self.register_student).grid(row=0, column=0, padx=10)
        tk.Button(btn_frame, text="Cancel", font=("Segoe UI", 11),
                 bg='transparent', fg='#888888', width=12, height=2, bd=0,
                 command=self.window.destroy).grid(row=0, column=1, padx=10)
        
        self.result = None
    
    def register_student(self):
        student_id = self.entries["student_id"].get().strip()
        name = self.entries["name"].get().strip()
        email = self.entries["email"].get().strip()
        department = self.entries["department"].get().strip()
        
        if not all([student_id, name, email, department]):
            messagebox.showwarning("Error", "All fields are required!")
            return
        
        self.result = (student_id, name, email, department)
        self.window.destroy()


class ModernButton(tk.Canvas):
    def __init__(self, parent, text, command, width=220, height=55, color="#0078D4", hover_color="#106EBE", **kwargs):
        super().__init__(parent, width=width, height=height, bg='#0f3460', highlightthickness=0, **kwargs)
        self.command = command
        self.default_color = color
        self.hover_color = hover_color
        self.is_hovered = False
        self.text = text
        self.width = width
        self.height = height
        self.draw_button()
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)
    
    def draw_button(self):
        self.delete("all")
        color = self.hover_color if self.is_hovered else self.default_color
        self.create_rounded_rect(2, 2, self.width-2, self.height-2, radius=15, fill=color, outline="")
        self.create_text(self.width/2, self.height/2, text=self.text, fill="white", font=("Segoe UI", 11, "bold"))
    
    def create_rounded_rect(self, x1, y1, x2, y2, radius=20, **kwargs):
        points = [x1+radius, y1, x2-radius, y1, x2, y1, x2, y2-radius, x2-radius, y2, x1+radius, y2, x1, y2, x1, y1+radius]
        return self.create_polygon(points, smooth=True, **kwargs)
    
    def on_enter(self, e): self.is_hovered = True; self.draw_button()
    def on_leave(self, e): self.is_hovered = False; self.draw_button()
    def on_click(self, e): self.command()


class AttendanceApp:
    def __init__(self, root, username, role, full_name):
        global current_user
        current_user = {"username": username, "role": role, "full_name": full_name}
        
        self.root = root
        self.root.title("Face Attendance System")
        self.root.geometry("1000x650")
        self.root.configure(bg='#0f3460')
        self.root.resizable(False, False)
        
        self.center_window()
        self.create_header()
        self.create_sidebar()
        self.create_main_content()
        self.create_footer()
        self.load_stats()
    
    def center_window(self):
        self.root.update_idletasks()
        width = 1000
        height = 650
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_header(self):
        header = tk.Frame(self.root, bg='#1a1a2e', height=80)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        title = tk.Label(header, text="Face Attendance System", font=("Segoe UI", 22, "bold"),
                        bg='#1a1a2e', fg='white')
        title.pack(side='left', padx=30, pady=20)
        
        user_frame = tk.Frame(header, bg='#1a1a2e')
        user_frame.pack(side='right', padx=30)
        
        tk.Label(user_frame, text=f"Welcome, {current_user['full_name']}", 
                font=("Segoe UI", 11), bg='#1a1a2e', fg='#00d4ff').pack(anchor='e')
        tk.Label(user_frame, text=current_user['role'].upper(), 
                font=("Segoe UI", 9), bg='#1a1a2e', fg='#888888').pack(anchor='e')
        
        logout_btn = tk.Button(header, text="Logout", font=("Segoe UI", 10), bg='#e74c3c', fg='white',
                              bd=0, padx=15, pady=5, cursor='hand2', command=self.logout)
        logout_btn.pack(side='right', pady=25, padx=20)
    
    def create_sidebar(self):
        sidebar = tk.Frame(self.root, bg='#16213e', width=200)
        sidebar.pack(side='left', fill='y')
        sidebar.pack_propagate(False)
        
        menu_items = [
            ("Dashboard", self.on_dashboard),
            ("Register Student", self.on_register),
            ("Build Database", self.on_build),
            ("Start Attendance", self.on_recognize),
            ("View Students", self.on_view_students),
            ("View Reports", self.on_view_reports),
        ]
        
        for text, cmd in menu_items:
            btn = tk.Button(sidebar, text=text, font=("Segoe UI", 11), bg='#16213e', fg='white',
                           bd=0, pady=15, padx=20, anchor='w', cursor='hand2', command=cmd)
            btn.pack(fill='x')
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg='#1a1a2e'))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg='#16213e'))
    
    def create_main_content(self):
        self.content = tk.Frame(self.root, bg='#0f3460')
        self.content.pack(side='left', fill='both', expand=True, padx=20, pady=20)
        
        self.dashboard_frame = tk.Frame(self.content, bg='#0f3460')
        self.dashboard_frame.pack(fill='both', expand=True)
        
        self.show_dashboard()
    
    def show_dashboard(self):
        for widget in self.dashboard_frame.winfo_children():
            widget.destroy()
        
        title = tk.Label(self.dashboard_frame, text="Dashboard Overview", 
                        font=("Segoe UI", 20, "bold"), bg='#0f3460', fg='white')
        title.pack(anchor='w', pady=(0, 20))
        
        stats_frame = tk.Frame(self.dashboard_frame, bg='#0f3460')
        stats_frame.pack(fill='x', pady=10)
        
        self.stats = {}
        stats_data = [
            ("Total Students", "0", "#3498db"),
            ("Today's Present", "0", "#2ecc71"),
            ("Today's Absent", "0", "#e74c3c"),
            ("Total Records", "0", "#9b59b6")
        ]
        
        for i, (label, val, color) in enumerate(stats_data):
            card = tk.Frame(stats_frame, bg='#1a1a2e', width=200, height=120)
            card.pack(side='left', padx=10, pady=10)
            card.pack_propagate(False)
            
            tk.Label(card, text=label, font=("Segoe UI", 11), bg='#1a1a2e', 
                    fg='#888888').pack(pady=(20, 5))
            
            val_label = tk.Label(card, text=val, font=("Segoe UI", 28, "bold"), 
                                bg='#1a1a2e', fg=color)
            val_label.pack()
            
            self.stats[label] = val_label
        
        info_frame = tk.Frame(self.dashboard_frame, bg='#1a1a2e', height=250)
        info_frame.pack(fill='both', pady=20)
        info_frame.pack_propagate(False)
        
        tk.Label(info_frame, text="Quick Actions", font=("Segoe UI", 14, "bold"),
                bg='#1a1a2e', fg='white').pack(anchor='w', padx=20, pady=15)
        
        actions_frame = tk.Frame(info_frame, bg='#1a1a2e')
        actions_frame.pack(fill='x', padx=20)
        
        ModernButton(actions_frame, "Start Attendance", self.on_recognize, 
                    width=180, color="#2ecc71").pack(side='left', padx=10)
        ModernButton(actions_frame, "Register Student", self.on_register,
                    width=180, color="#3498db").pack(side='left', padx=10)
        ModernButton(actions_frame, "Build Database", self.on_build,
                    width=180, color="#9b59b6").pack(side='left', padx=10)
    
    def load_stats(self):
        total_students = 0
        if os.path.exists(STUDENTS_FILE):
            df = pd.read_csv(STUDENTS_FILE)
            total_students = len(df)
        
        today_present = 0
        today_absent = 0
        total_records = 0
        
        if os.path.exists(ATTENDANCE_FILE):
            df = pd.read_csv(ATTENDANCE_FILE)
            total_records = len(df)
            today_str = datetime.now().strftime("%Y-%m-%d")
            if "Date" in df.columns:
                today_df = df[df["Date"] == today_str]
                today_present = len(today_df)
                today_absent = max(0, total_students - today_present)
        
        self.stats["Total Students"].config(text=str(total_students))
        self.stats["Today's Present"].config(text=str(today_present))
        self.stats["Today's Absent"].config(text=str(today_absent))
        self.stats["Total Records"].config(text=str(total_records))
    
    def create_footer(self):
        footer = tk.Frame(self.root, bg='#1a1a2e', height=35)
        footer.pack(side='bottom', fill='x')
        footer.pack_propagate(False)
        
        tk.Label(footer, text="Smart Face Attendance System v2.0 | Secure Login System",
                font=("Segoe UI", 9), bg='#1a1a2e', fg='#666666').pack(pady=8)
    
    def logout(self):
        if messagebox.askyesno("Logout", "Are you sure you want to logout?"):
            self.root.destroy()
            LoginWindow(lambda u, r, n: AttendanceApp(tk.Tk(), u, r, n))
    
    def on_dashboard(self):
        self.load_stats()
        self.show_dashboard()
    
    def on_register(self):
        form = StudentRegistrationForm(self.root)
        self.root.wait_window(form.window)
        if form.result:
            student_id, name, email, department = form.result
            register_student_logic(student_id, name, email, department)
            self.load_stats()
    
    def on_build(self):
        build_embeddings_logic()
    
    def on_recognize(self):
        recognize_attendance_logic()
        self.load_stats()
    
    def on_view_students(self):
        if not os.path.exists(STUDENTS_FILE):
            messagebox.showinfo("Info", "No students registered yet.")
            return
        
        df = pd.read_csv(STUDENTS_FILE)
        if df.empty:
            messagebox.showinfo("Info", "No students registered yet.")
            return
        
        view_window = tk.Toplevel(self.root)
        view_window.title("Registered Students")
        view_window.geometry("600x450")
        view_window.configure(bg='#16213e')
        
        tk.Label(view_window, text="Student Records", font=("Segoe UI", 16, "bold"),
                bg='#16213e', fg='white').pack(pady=15)
        
        tree_frame = tk.Frame(view_window, bg='#16213e')
        tree_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        tree = ttk.Treeview(tree_frame, columns=("ID", "Name", "Email", "Department"), 
                           show="headings", height=15)
        tree.heading("ID", text="Student ID")
        tree.heading("Name", text="Name")
        tree.heading("Email", text="Email")
        tree.heading("Department", text="Department")
        
        for col in ("ID", "Name", "Email", "Department"):
            tree.column(col, width=140)
        
        for _, row in df.iterrows():
            tree.insert("", "end", values=(row["StudentID"], row["Name"], row["Email"], row["Department"]))
        
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def on_view_reports(self):
        if not os.path.exists(ATTENDANCE_FILE):
            messagebox.showinfo("Info", "No attendance records yet.")
            return
        
        df = pd.read_csv(ATTENDANCE_FILE)
        if df.empty:
            messagebox.showinfo("Info", "No attendance records yet.")
            return
        
        view_window = tk.Toplevel(self.root)
        view_window.title("Attendance Report")
        view_window.geometry("700x500")
        view_window.configure(bg='#16213e')
        
        tk.Label(view_window, text="Attendance Report", font=("Segoe UI", 16, "bold"),
                bg='#16213e', fg='white').pack(pady=15)
        
        filter_frame = tk.Frame(view_window, bg='#16213e')
        filter_frame.pack(fill='x', padx=20)
        
        tk.Label(filter_frame, text="Filter by Date:", bg='#16213e', fg='white',
                font=("Segoe UI", 10)).pack(side='left', pady=5)
        
        date_entry = tk.Entry(filter_frame, font=("Segoe UI", 10), width=15, bg='#1a1a2e', fg='white')
        date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        date_entry.pack(side='left', padx=10)
        
        def filter_report():
            date_val = date_entry.get().strip()
            for item in tree.get_children():
                tree.delete(item)
            filtered = df if not date_val else df[df["Date"] == date_val]
            for _, row in filtered.iterrows():
                tree.insert("", "end", values=(row["Name"], row["Date"], row["Time"]))
        
        tk.Button(filter_frame, text="Filter", command=filter_report, bg='#0078D4', fg='white',
                 font=("Segoe UI", 10), bd=0, padx=15).pack(side='left')
        
        tree_frame = tk.Frame(view_window, bg='#16213e')
        tree_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        tree = ttk.Treeview(tree_frame, columns=("Name", "Date", "Time"), show="headings", height=15)
        tree.heading("Name", text="Student Name")
        tree.heading("Date", text="Date")
        tree.heading("Time", text="Time")
        
        for _, row in df.iterrows():
            tree.insert("", "end", values=(row["Name"], row["Date"], row["Time"]))
        
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")


def main():
    LoginWindow(lambda u, r, n: AttendanceApp(tk.Tk(), u, r, n))


if __name__ == "__main__":
    main()