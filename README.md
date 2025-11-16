# Face Recognition Attendance System

An attendance management system that uses face recognition to automatically track student attendance. Built for educational institutions to replace manual attendance processes.

## Features

- Face recognition for automatic student identification
- Course-based attendance tracking
- Admin and student portals
- Automated email notifications
- Excel report generation
- Real-time webcam capture

## Tech Stack

- Python 3.10
- DeepFace (face recognition)
- Gradio (web interface)
- TensorFlow
- OpenCV
- Pandas

## Installation

Clone the repository:
```bash
git clone git@github.com:praveen-solanki/AMS-Face-Recognition-System.git
cd AMS-Face-Recognition-System
```

Install dependencies:
```bash
pip install -r requirements.txt
```

Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your email credentials
```

Run the application:
```bash
python backend/app_gradio.py
```

Access at http://localhost:8000

## Usage

**Admin Login:**
- Username: admin
- Password: admin123

**Admin Functions:**
1. Register students with photos
2. Create and manage courses
3. Mark attendance by capturing photos
4. Generate attendance reports
5. Send email notifications

**Student Login:**
- Use student ID and password (set during registration)
- View attendance history
- Check enrolled courses

## Configuration

For email notifications, add your credentials to `.env`:
```
EMAIL_USER=your_email@gmail.com
EMAIL_PASSWORD=your_app_password
```

Note: Use App Password for Gmail (not your regular password)

## Project Structure

```
├── app.py                      # Main application
├── backend/
│   ├── models_json.py         # Database operations
│   ├── face_service_deepface.py  # Face recognition
│   ├── email_service_yagmail.py  # Email service
│   └── report_generator.py    # Report generation
├── data/                      # Database files
├── uploads/                   # Temporary uploads
└── reports/                   # Generated reports
```

## Deployment

The system can be deployed on:
- Hugging Face Spaces (recommended)
- Render.com
- Railway.app

See `README_DEPLOYMENT.md` for deployment instructions.

## How It Works

1. Students register with their photo
2. Face is encoded using FaceNet model
3. During attendance, photo is captured
4. System matches face with database
5. Attendance is marked and email sent
6. Reports can be generated anytime

## Requirements

- Python 3.10+
- Webcam for live capture
- 4GB RAM minimum
- Email account for notifications

## License

MIT

## Author

Praveen Solanki
- GitHub: [@praveen-solanki](https://github.com/praveen-solanki)
