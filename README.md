# Face Recognition Login System

A real-time biometric login system built with Python, Tkinter, OpenCV, and SQLite. It captures face samples from a webcam, trains an LBPH face-recognition model, authenticates authorized users, denies unknown faces, and stores login activity logs.

## Features

- Webcam-based face detection
- Authorized user enrollment
- LBPH face recognition using OpenCV
- Secure login decision: access granted or denied
- SQLite user database and login history
- Tkinter desktop GUI
- Local model and sample storage under `data/`

## Project Structure

```text
.
|-- main.py
|-- requirements.txt
|-- src/
|   `-- face_login/
|       |-- config.py
|       |-- database.py
|       |-- gui.py
|       `-- vision.py
`-- tests/
    `-- test_database.py
```

## Setup

The project is already initialized in `.venv`. To repair or reinstall dependencies, run:

```powershell
.\setup.bat
```

OpenCV face recognition requires `opencv-contrib-python`, not only `opencv-python`, because the LBPH recognizer lives in the OpenCV contrib package.

You can also run the PowerShell setup script with bypass:

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\setup.ps1
```

Manual setup is only needed if you are not using the included scripts:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

Use the batch launcher:

```powershell
.\run.bat
```

You can also run the PowerShell launcher with bypass:

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\run.ps1
```

or double-click `run.bat`.

## How To Use

1. Open the **Sign Up** tab.
2. Enter a username and full name.
3. Click **Create Account**.
4. Click **Start Camera**.
5. Click **Capture Face** and keep the user's face centered until all samples are captured.
6. Click **Train Model**.
7. Open the **Login** tab and click **Login With Face** to authenticate the current webcam user.
8. Review login attempts in the **Activity** tab.

## Data Stored Locally

The system creates a `data/` folder at runtime:

- `data/face_login.db` stores users and login logs.
- `data/faces/<user_id>/` stores captured grayscale face samples.
- `data/models/lbph_model.yml` stores the trained recognition model.

The `data/` directory is ignored by Git so private biometric samples and logs are not committed accidentally.

## Security Notes

This project reduces password dependency and logs all login attempts, but production biometric systems should also add anti-spoofing, encrypted storage, secure model access, role-based authorization, audit retention rules, and multi-factor authentication for sensitive environments.

## Tests

The database tests do not require a webcam or OpenCV:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```
