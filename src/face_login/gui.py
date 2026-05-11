from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

from .config import DEFAULT_SAMPLE_COUNT
from .database import Database
from .vision import FaceRecognizer, VisionDependencyError, require_cv2


class FaceLoginApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Face Recognition Login System")
        self.root.geometry("980x640")
        self.root.minsize(880, 560)

        self.db = Database()
        self.recognizer: FaceRecognizer | None = None
        self.capture = None
        self.current_frame = None
        self.preview_image = None
        self.camera_running = False

        self.capture_user_id: int | None = None
        self.samples_remaining = 0
        self.sample_skip_frames = 0

        self.signup_username_var = tk.StringVar()
        self.signup_full_name_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready. Start the camera to enroll or login.")

        self._build_styles()
        self._build_ui()
        self.refresh_users()
        self.refresh_logs()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build_styles(self) -> None:
        style = ttk.Style()
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("Section.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("Status.TLabel", font=("Segoe UI", 10))
        style.configure("Primary.TButton", padding=(12, 8))
        style.configure("Panel.TFrame", padding=16)

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=16)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=3)
        container.columnconfigure(1, weight=2)
        container.rowconfigure(1, weight=1)

        header = ttk.Label(container, text="Face Recognition Login System", style="Title.TLabel")
        header.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        camera_area = ttk.Frame(container)
        camera_area.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        camera_area.columnconfigure(0, weight=1)
        camera_area.rowconfigure(0, weight=1)

        self.preview_label = ttk.Label(camera_area, anchor="center", background="#111827")
        self.preview_label.grid(row=0, column=0, sticky="nsew")
        self.preview_label.configure(text="Camera preview", foreground="#ffffff")

        camera_actions = ttk.Frame(camera_area)
        camera_actions.grid(row=1, column=0, sticky="ew", pady=(12, 0))
        camera_actions.columnconfigure((0, 1), weight=1)
        ttk.Button(camera_actions, text="Start Camera", command=self.start_camera, style="Primary.TButton").grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        ttk.Button(camera_actions, text="Stop Camera", command=self.stop_camera, style="Primary.TButton").grid(
            row=0, column=1, sticky="ew", padx=(6, 0)
        )

        panel = ttk.Frame(container, style="Panel.TFrame")
        panel.grid(row=1, column=1, sticky="nsew")
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(0, weight=1)
        panel.rowconfigure(1, weight=0)

        self.notebook = ttk.Notebook(panel)
        self.notebook.grid(row=0, column=0, sticky="nsew")

        signup_tab = ttk.Frame(self.notebook, padding=14)
        login_tab = ttk.Frame(self.notebook, padding=14)
        activity_tab = ttk.Frame(self.notebook, padding=14)
        self.notebook.add(signup_tab, text="Sign Up")
        self.notebook.add(login_tab, text="Login")
        self.notebook.add(activity_tab, text="Activity")

        self._build_signup_tab(signup_tab)
        self._build_login_tab(login_tab)
        self._build_activity_tab(activity_tab)

        ttk.Label(panel, textvariable=self.status_var, wraplength=350, style="Status.TLabel").grid(
            row=1, column=0, sticky="ew", pady=(12, 0)
        )

    def _build_signup_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(2, weight=1)

        ttk.Label(parent, text="Create New User", style="Section.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 10)
        )

        form = ttk.LabelFrame(parent, text="Sign Up Details", padding=12)
        form.grid(row=1, column=0, sticky="ew")
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="Username").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(form, textvariable=self.signup_username_var).grid(row=0, column=1, sticky="ew", pady=4)
        ttk.Label(form, text="Full name").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(form, textvariable=self.signup_full_name_var).grid(row=1, column=1, sticky="ew", pady=4)

        actions = ttk.Frame(form)
        actions.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        actions.columnconfigure((0, 1), weight=1)

        ttk.Button(actions, text="Create Account", command=self.signup_user, style="Primary.TButton").grid(
            row=0, column=0, sticky="ew", padx=(0, 6), pady=4
        )
        ttk.Button(actions, text="Capture Face", command=self.capture_samples, style="Primary.TButton").grid(
            row=0, column=1, sticky="ew", padx=(6, 0), pady=4
        )
        ttk.Button(actions, text="Train Model", command=self.train_model, style="Primary.TButton").grid(
            row=1, column=0, columnspan=2, sticky="ew", pady=4
        )

        users_frame = ttk.LabelFrame(parent, text="Registered Users", padding=8)
        users_frame.grid(row=2, column=0, sticky="nsew", pady=(14, 0))
        users_frame.rowconfigure(0, weight=1)
        users_frame.columnconfigure(0, weight=1)

        columns = ("username", "name")
        self.users = ttk.Treeview(users_frame, columns=columns, show="headings", height=9)
        self.users.heading("username", text="Username")
        self.users.heading("name", text="Full Name")
        self.users.column("username", width=110, stretch=False)
        self.users.column("name", width=180, stretch=True)
        self.users.grid(row=0, column=0, sticky="nsew")

    def _build_login_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)

        ttk.Label(parent, text="Face Login", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Button(parent, text="Login With Face", command=self.login_with_face, style="Primary.TButton").grid(
            row=1, column=0, sticky="ew", pady=(16, 8)
        )
        ttk.Button(parent, text="Train Latest Samples", command=self.train_model, style="Primary.TButton").grid(
            row=2, column=0, sticky="ew", pady=8
        )

    def _build_activity_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)

        logs_frame = ttk.LabelFrame(parent, text="Recent Login Activity", padding=8)
        logs_frame.grid(row=0, column=0, sticky="nsew")
        logs_frame.columnconfigure(0, weight=1)
        logs_frame.rowconfigure(0, weight=1)

        columns = ("time", "user", "status")
        self.logs = ttk.Treeview(logs_frame, columns=columns, show="headings", height=10)
        self.logs.heading("time", text="Time")
        self.logs.heading("user", text="User")
        self.logs.heading("status", text="Status")
        self.logs.column("time", width=145, stretch=False)
        self.logs.column("user", width=95, stretch=True)
        self.logs.column("status", width=80, stretch=False)
        self.logs.grid(row=0, column=0, sticky="nsew")

        ttk.Button(parent, text="Refresh Logs", command=self.refresh_logs, style="Primary.TButton").grid(
            row=1, column=0, sticky="ew", pady=(12, 0)
        )

    def start_camera(self) -> None:
        if self.camera_running:
            return
        try:
            cv2 = require_cv2()
            self.recognizer = FaceRecognizer()
            self.capture = cv2.VideoCapture(0)
            if not self.capture.isOpened():
                raise VisionDependencyError("Could not open webcam.")
        except VisionDependencyError as exc:
            self.status_var.set(str(exc))
            messagebox.showerror("Camera unavailable", str(exc))
            return

        self.camera_running = True
        self.status_var.set("Camera started. Keep your face centered and well lit.")
        self._update_camera()

    def stop_camera(self) -> None:
        self.camera_running = False
        self.capture_user_id = None
        self.samples_remaining = 0
        if self.capture is not None:
            self.capture.release()
            self.capture = None
        self.status_var.set("Camera stopped.")

    def capture_samples(self) -> None:
        if not self._ensure_camera():
            return

        username = self.signup_username_var.get()
        full_name = self.signup_full_name_var.get()
        try:
            user = self.db.get_or_create_user(username, full_name)
        except ValueError as exc:
            messagebox.showwarning("User details needed", str(exc))
            return

        self.capture_user_id = user.id
        self.samples_remaining = DEFAULT_SAMPLE_COUNT
        self.sample_skip_frames = 0
        self.status_var.set(f"Capturing {DEFAULT_SAMPLE_COUNT} samples for {user.username}. Look at the camera.")

    def signup_user(self) -> None:
        try:
            user = self.db.create_user(self.signup_username_var.get(), self.signup_full_name_var.get())
        except ValueError as exc:
            messagebox.showwarning("Sign up failed", str(exc))
            return

        self.status_var.set(f"Account created for {user.full_name}. Capture face samples next.")
        self.refresh_users()

    def train_model(self) -> None:
        try:
            if self.recognizer is None:
                self.recognizer = FaceRecognizer()
            sample_count = self.recognizer.train()
        except (VisionDependencyError, ValueError) as exc:
            messagebox.showerror("Training failed", str(exc))
            self.status_var.set(str(exc))
            return

        self.status_var.set(f"Training complete using {sample_count} face samples.")

    def login_with_face(self) -> None:
        if not self._ensure_camera() or self.recognizer is None:
            return
        if self.current_frame is None:
            self.status_var.set("No camera frame is available yet.")
            return

        prediction = self.recognizer.predict(self.current_frame)
        if prediction.accepted and prediction.user_id is not None:
            user = self.db.get_user_by_id(prediction.user_id)
            if user and user.is_active:
                self.db.record_login(
                    status="GRANTED",
                    user_id=user.id,
                    username=user.username,
                    confidence=prediction.confidence,
                    message=prediction.message,
                )
                self.status_var.set(
                    f"Access granted: {user.full_name} ({prediction.confidence:.2f})"
                )
            else:
                self.db.record_login(
                    status="DENIED",
                    confidence=prediction.confidence,
                    message="Recognized label is not an active user.",
                )
                self.status_var.set("Access denied. User is inactive or missing.")
        else:
            self.db.record_login(
                status="DENIED",
                confidence=prediction.confidence,
                message=prediction.message,
            )
            confidence = "" if prediction.confidence is None else f" ({prediction.confidence:.2f})"
            self.status_var.set(f"Access denied. {prediction.message}{confidence}")

        self.refresh_logs()

    def refresh_logs(self) -> None:
        for item in self.logs.get_children():
            self.logs.delete(item)
        for log in self.db.list_recent_logs(15):
            timestamp = log.created_at.replace("T", " ")[:19]
            self.logs.insert("", "end", values=(timestamp, log.username or "Unknown", log.status))

    def refresh_users(self) -> None:
        for item in self.users.get_children():
            self.users.delete(item)
        for user in self.db.list_active_users():
            self.users.insert("", "end", values=(user.username, user.full_name))

    def _update_camera(self) -> None:
        if not self.camera_running or self.capture is None:
            return

        cv2 = require_cv2()
        ok, frame = self.capture.read()
        if not ok:
            self.status_var.set("Could not read from the webcam.")
            self.stop_camera()
            return

        self.current_frame = frame.copy()
        display_frame = frame.copy()

        if self.recognizer is not None:
            faces = self.recognizer.detect_faces(frame)
            for index, (x, y, width, height) in enumerate(faces):
                color = (34, 197, 94) if index == 0 else (251, 191, 36)
                cv2.rectangle(display_frame, (x, y), (x + width, y + height), color, 2)

            if self.capture_user_id is not None and self.samples_remaining > 0:
                self._capture_enrollment_frame(frame, faces)

        rgb = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb)
        image.thumbnail((620, 460))
        self.preview_image = ImageTk.PhotoImage(image=image)
        self.preview_label.configure(image=self.preview_image, text="")

        self.root.after(30, self._update_camera)

    def _capture_enrollment_frame(self, frame, faces: list[tuple[int, int, int, int]]) -> None:
        if self.recognizer is None or self.capture_user_id is None:
            return
        if not faces:
            self.status_var.set("No face detected. Move closer to the camera.")
            return

        self.sample_skip_frames += 1
        if self.sample_skip_frames < 4:
            return
        self.sample_skip_frames = 0

        face_image = self.recognizer.extract_face(frame, faces[0])
        self.recognizer.save_sample(self.capture_user_id, face_image)
        self.samples_remaining -= 1

        if self.samples_remaining <= 0:
            self.status_var.set("Samples captured. Train the model before login.")
            self.capture_user_id = None
            self.refresh_users()
        else:
            captured = DEFAULT_SAMPLE_COUNT - self.samples_remaining
            self.status_var.set(f"Captured {captured}/{DEFAULT_SAMPLE_COUNT} samples.")

    def _ensure_camera(self) -> bool:
        if not self.camera_running:
            self.start_camera()
        return self.camera_running

    def close(self) -> None:
        self.stop_camera()
        self.root.destroy()


def run_app() -> None:
    root = tk.Tk()
    app = FaceLoginApp(root)
    root.mainloop()
