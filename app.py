"""
Attendance Management System with Gradio Frontend
Complete system with face recognition, course management, and reports
"""
import gradio as gr
import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from backend.models_json import Database
from backend.face_service_deepface import FaceRecognitionService
from backend.email_service_yagmail import EmailService
from backend.report_generator import ReportGenerator
import tempfile

# Initialize services
db = Database()
face_service = FaceRecognitionService()
email_service = EmailService()
report_gen = ReportGenerator()

# Ensure folders exist
os.makedirs('uploads', exist_ok=True)
os.makedirs('reports', exist_ok=True)
os.makedirs('data', exist_ok=True)

# Initialize default admin if not exists
if not db.get_all_admins():
    db.add_admin('admin', generate_password_hash('admin123'), 'admin@example.com')

# Global state for logged-in user
current_user = {"username": None, "is_admin": False}

# ============= AUTHENTICATION FUNCTIONS =============

def admin_login(username, password):
    admin = db.get_admin(username)
    if admin and check_password_hash(admin['password'], password):
        current_user["username"] = username
        current_user["is_admin"] = True
        return (
            f"✅ Welcome Admin {username}!", 
            gr.update(visible=False),  # Hide login
            gr.update(visible=True),   # Show main section
            gr.update(visible=True),   # Show admin tabs
            gr.update(visible=False)   # Hide student tab
        )
    return "❌ Invalid admin credentials", gr.update(visible=True), gr.update(visible=False), gr.update(visible=False), gr.update(visible=False)

def student_login(username, password):
    student = db.get_student_by_id(username)
    if student and student.get('password') and check_password_hash(student['password'], password):
        current_user["username"] = username
        current_user["is_admin"] = False
        return (
            f"✅ Welcome {student['name']}!", 
            gr.update(visible=False),  # Hide login
            gr.update(visible=True),   # Show main section
            gr.update(visible=False),  # Hide admin tabs
            gr.update(visible=True)    # Show student tab
        )
    return "❌ Invalid student credentials", gr.update(visible=True), gr.update(visible=False), gr.update(visible=False), gr.update(visible=False)

def logout():
    current_user["username"] = None
    current_user["is_admin"] = False
    return "Logged out successfully", gr.update(visible=True), gr.update(visible=False), gr.update(visible=False), gr.update(visible=False)

# ============= COURSE MANAGEMENT =============

def add_course(course_id, course_name, description):
    if not current_user["is_admin"]:
        return "❌ Admin access required", "", "", "", gr.update(), gr.update(), gr.update(), gr.update()
    try:
        db.add_course(course_id, course_name, description)
        
        # Get updated course list
        courses = db.get_all_courses()
        course_choices = [c['course_id'] for c in courses]
        
        return (
            f"✅ Course {course_name} added successfully",
            "",  # Clear course_id
            "",  # Clear course_name
            "",  # Clear description
            gr.update(choices=course_choices),  # Update enrollment dropdown
            gr.update(choices=course_choices),  # Update view course dropdown
            gr.update(choices=["Select..."] + course_choices),  # Update attendance dropdown
            gr.update(choices=course_choices, value=[])  # Update registration dropdown
        )
    except ValueError as e:
        courses = db.get_all_courses()
        course_choices = [c['course_id'] for c in courses]
        return f"❌ {str(e)}", "", "", "", gr.update(choices=course_choices), gr.update(choices=course_choices), gr.update(choices=["Select..."] + course_choices), gr.update(choices=course_choices)

def get_courses_list():
    courses = db.get_all_courses()
    if not courses:
        return "No courses available"
    return "\n".join([f"{c['course_id']}: {c['course_name']}" for c in courses])

def delete_course(course_id):
    if not current_user["is_admin"]:
        return "❌ Admin access required", "", gr.update(), gr.update(), gr.update(), gr.update()
    
    # Get course name before deletion
    course = db.get_course(course_id)
    course_name = course['course_name'] if course else course_id
    
    # Delete course (also removes students from it)
    db.delete_course(course_id)
    
    # Get updated course list
    courses = db.get_all_courses()
    course_choices = [c['course_id'] for c in courses]
    
    return (
        f"✅ Course {course_name} deleted and all students removed from it",
        "",  # Clear delete field
        gr.update(choices=course_choices),  # Update enrollment dropdown
        gr.update(choices=course_choices),  # Update view course dropdown
        gr.update(choices=["Select..."] + course_choices),  # Update attendance dropdown
        gr.update(choices=course_choices, value=[])  # Update registration dropdown
    )

# ============= STUDENT MANAGEMENT =============

def register_student(student_id, name, email, password, photo, courses):
    if not current_user["is_admin"]:
        return "❌ Admin access required", "", "", "", "student123", [], None
    
    if photo is None:
        return "❌ Please upload a photo", "", "", "", "student123", [], None
    
    try:
        # Photo is already a file path from Gradio
        # Generate face encoding directly from the path
        encoding = face_service.encode_face_from_image(photo)
        
        if encoding is None:
            return "❌ No face detected in image. Please upload a clear photo with visible face.", "", "", "", "student123", [], None
        
        # Save to database
        db.add_student(student_id, name, email, encoding, generate_password_hash(password))
        
        # Enroll in selected courses
        if courses:
            for course_id in courses:
                db.enroll_student_in_course(student_id, course_id)
        
        course_list = ", ".join(courses) if courses else "None"
        message = f"✅ Student {name} registered successfully!\n📧 Default password: {password}\n📚 Enrolled in: {course_list}"
        
        # Return message and clear all fields
        return message, "", "", "", "student123", [], None
    except Exception as e:
        return f"❌ Error: {str(e)}", "", "", "", "student123", [], None

def get_students_list():
    students = db.get_all_students()
    if not students:
        return "No students registered"
    result = []
    for s in students:
        courses = s.get('courses', [])
        course_str = ", ".join(courses) if courses else "No courses"
        result.append(f"{s['student_id']}: {s['name']} - Courses: [{course_str}]")
    return "\n".join(result)

def get_students_by_course_display(course_id):
    if not course_id or course_id == "Select...":
        return "Please select a course"
    
    course = db.get_course(course_id)
    course_name = course['course_name'] if course else 'Unknown'
    
    students = db.get_students_by_course(course_id)
    if not students:
        return f"No students enrolled in {course_name}"
    
    result = f"📚 Students enrolled in {course_name}:\n\n"
    for s in students:
        result += f"• {s['student_id']}: {s['name']} ({s['email']})\n"
    return result

def enroll_student(student_id, course_id):
    if not current_user["is_admin"]:
        return "❌ Admin access required", "", None
    
    if db.enroll_student_in_course(student_id, course_id):
        course = db.get_course(course_id)
        course_name = course['course_name'] if course else course_id
        return f"✅ Student {student_id} enrolled in {course_name}", "", None
    return f"❌ Failed to enroll student", "", None

def unenroll_student(student_id, course_id):
    if not current_user["is_admin"]:
        return "❌ Admin access required", "", None
    
    if db.unenroll_student_from_course(student_id, course_id):
        course = db.get_course(course_id)
        course_name = course['course_name'] if course else course_id
        return f"✅ Student {student_id} removed from {course_name}", "", None
    return f"❌ Failed to remove student", "", None

def delete_student(student_id):
    if not current_user["is_admin"]:
        return "❌ Admin access required"
    db.delete_student(student_id)
    return f"✅ Student {student_id} and all records deleted"

# ============= ATTENDANCE =============

def mark_attendance(course_id, photo):
    if not current_user["is_admin"]:
        return "❌ Admin access required", None, None
    
    if not course_id or course_id == "Select...":
        return "❌ Please select a course", None, None
    
    if photo is None:
        return "❌ Please upload a photo or capture from webcam", None, None
    
    try:
        # Get course name first
        course = db.get_course(course_id)
        course_name = course['course_name'] if course else 'Unknown'
        
        # Get only students enrolled in this course
        enrolled_students = db.get_students_by_course(course_id)
        if not enrolled_students:
            return f"❌ No students enrolled in {course_name}", None, None
        
        # Photo is already a file path from Gradio
        # Generate encoding directly from the path
        encoding = face_service.encode_face_from_image(photo)
        
        if encoding is None:
            return "❌ No face detected in image. Please ensure face is clearly visible.", None, None
        
        # Prepare data for recognition (only enrolled students)
        known_encodings = [s['face_encoding'] for s in enrolled_students]
        known_ids = [{'student_id': s['student_id'], 'name': s['name'], 'email': s['email']} 
                    for s in enrolled_students]
        
        # Recognize face
        match = face_service.recognize_face(encoding, known_encodings, known_ids)
        
        if match:
            # Check if student is enrolled in this course
            student_courses = db.get_student_courses(match['student_id'])
            if course_id not in student_courses:
                return f"❌ {match['name']} is not enrolled in {course_name}", None, None
            
            result = db.mark_attendance_with_course(match['student_id'], match['name'], course_id)
            
            if result['status'] == 'already_marked':
                return f"⚠️ Attendance already marked for:\n👤 {match['name']} ({match['student_id']})\n📚 Course: {course_name}\n📅 Date: {datetime.now().strftime('%Y-%m-%d')}", None, None
            else:
                # Send email
                today = datetime.now().strftime("%Y-%m-%d")
                email_sent = email_service.send_attendance_report(
                    match['email'],
                    match['name'],
                    today,
                    f'Present in {course_name}',
                    None
                )
                
                email_status = "📧 Email sent!" if email_sent else "⚠️ Email not sent (check configuration)"
                
                message = f"✅ Attendance Marked Successfully!\n\n👤 Student: {match['name']} ({match['student_id']})\n📚 Course: {course_name}\n📅 Date: {today}\n⏰ Time: {datetime.now().strftime('%H:%M:%S')}\n🎯 Confidence: {match['confidence']:.1%}\n{email_status}"
                
                # Return message and None values to clear the fields
                return message, None, None
        else:
            return f"❌ Face not recognized or student not enrolled in {course_name}\n\nPlease ensure:\n• Student is registered\n• Student is enrolled in this course\n• Face is clearly visible\n• Good lighting conditions", None, None
    except Exception as e:
        return f"❌ Error: {str(e)}", None, None

def get_today_attendance():
    today = datetime.now().strftime("%Y-%m-%d")
    attendance = db.get_attendance_by_date(today)
    if not attendance:
        return f"No attendance marked for {today}"
    
    result = f"📅 Attendance for {today}:\n\n"
    for record in attendance:
        time = record['timestamp'].strftime('%H:%M:%S') if hasattr(record['timestamp'], 'strftime') else 'N/A'
        result += f"• {record['name']} ({record['student_id']}) - Course: {record.get('course_id', 'N/A')} - {time}\n"
    return result

# ============= REPORTS =============

def generate_report(date, course_id, send_emails):
    if not current_user["is_admin"]:
        return "❌ Admin access required", None
    
    try:
        # Get attendance records
        if course_id == "all":
            attendance_records = db.get_attendance_by_date(date)
            course_name = 'All Courses'
        else:
            attendance_records = db.get_attendance_by_date_and_course(date, course_id)
            course = db.get_course(course_id)
            course_name = course['course_name'] if course else 'Unknown Course'
        
        all_students = db.get_all_students()
        
        # Generate report
        report_path = report_gen.generate_attendance_report(
            attendance_records,
            all_students,
            date,
            course_name
        )
        
        present_count = len(attendance_records)
        total_count = len(all_students)
        absent_count = total_count - present_count
        
        message = f"✅ Report Generated Successfully!\n\n"
        message += f"📅 Date: {date}\n"
        message += f"📚 Course: {course_name}\n"
        message += f"👥 Total Students: {total_count}\n"
        message += f"✅ Present: {present_count}\n"
        message += f"❌ Absent: {absent_count}\n"
        message += f"📊 Attendance Rate: {(present_count/total_count*100) if total_count > 0 else 0:.1f}%\n"
        
        # Send emails if requested
        if send_emails:
            if not email_service.enabled:
                message += f"\n⚠️ Email service not configured!\n"
                message += f"Please set EMAIL_USER and EMAIL_PASSWORD in .env file"
            else:
                students_to_email = []
                for student in all_students:
                    status = 'Present' if any(
                        a['student_id'] == student['student_id'] 
                        for a in attendance_records
                    ) else 'Absent'
                    
                    students_to_email.append({
                        'email': student['email'],
                        'name': student['name'],
                        'status': status
                    })
                
                results = email_service.send_bulk_attendance_reports(
                    students_to_email,
                    date,
                    report_path
                )
                
                success_count = sum(1 for r in results if r['success'])
                message += f"\n📧 Emails sent: {success_count}/{len(results)}"
        
        message += f"\n\n📄 Report file ready for download!"
        
        return message, report_path
    except Exception as e:
        return f"❌ Error: {str(e)}", None

# ============= STUDENT DASHBOARD =============

def get_student_attendance():
    if current_user["is_admin"]:
        return "This is for students only"
    
    student = db.get_student_by_id(current_user["username"])
    if not student:
        return "Student not found"
    
    history = db.get_student_attendance_history(current_user["username"])
    
    if not history:
        return f"No attendance records for {student['name']}"
    
    result = f"📊 Attendance History for {student['name']}\n\n"
    result += f"Total Days Present: {len(history)}\n\n"
    
    for record in history:
        time = record['timestamp'].strftime('%H:%M:%S') if hasattr(record['timestamp'], 'strftime') else 'N/A'
        result += f"• {record['date']} - Course: {record.get('course_id', 'N/A')} - {time}\n"
    
    return result

# ============= CREATE GRADIO INTERFACE =============

with gr.Blocks(title="Attendance Management System", theme=gr.themes.Soft()) as app:
    gr.Markdown("# 🎓 Attendance Management System\n### Face Recognition Powered")
    
    with gr.Row():
        login_section = gr.Column(visible=True)
        main_section = gr.Column(visible=False)
    
    # ===== LOGIN SECTION =====
    with login_section:
        gr.Markdown("## 🔐 Login")
        
        with gr.Tab("Admin Login"):
            admin_username = gr.Textbox(label="Admin Username", placeholder="admin")
            admin_password = gr.Textbox(label="Password", type="password", placeholder="admin123")
            admin_login_btn = gr.Button("Login as Admin", variant="primary")
            admin_login_msg = gr.Textbox(label="Status", interactive=False)
        
        with gr.Tab("Student Login"):
            student_username = gr.Textbox(label="Student ID", placeholder="STU001")
            student_password = gr.Textbox(label="Password", type="password", placeholder="student123")
            student_login_btn = gr.Button("Login as Student", variant="primary")
            student_login_msg = gr.Textbox(label="Status", interactive=False)
    
    # ===== MAIN SECTION =====
    with main_section:
        logout_btn = gr.Button("🚪 Logout", size="sm")
        
        # Admin tabs (only visible for admins)
        admin_tabs = gr.Column(visible=False)
        # Student tab (only visible for students)
        student_tab = gr.Column(visible=False)
        
        with admin_tabs:
            gr.Markdown("## 👨‍💼 Admin Panel")
            with gr.Tabs():
                # REGISTER STUDENT TAB
                with gr.Tab("📝 Register Student"):
                    gr.Markdown("### Register New Student")
                    reg_student_id = gr.Textbox(label="Student ID", placeholder="STU001")
                    reg_name = gr.Textbox(label="Full Name", placeholder="John Doe")
                    reg_email = gr.Textbox(label="Email", placeholder="student@example.com")
                    reg_password = gr.Textbox(label="Default Password", value="student123")
                    reg_courses = gr.Dropdown(label="Enroll in Courses (select multiple)", 
                                             choices=[c['course_id'] for c in db.get_all_courses()],
                                             multiselect=True)
                    reg_photo = gr.Image(label="Upload Photo", type="filepath")
                    reg_btn = gr.Button("Register Student", variant="primary")
                    reg_output = gr.Textbox(label="Result", interactive=False)
                
                # TAKE ATTENDANCE TAB
                with gr.Tab("✅ Take Attendance"):
                    gr.Markdown("### Mark Attendance (Course-wise)")
                    att_course = gr.Dropdown(label="Select Course", choices=["Select..."] + [f"{c['course_id']}" for c in db.get_all_courses()])
                    att_photo = gr.Image(label="Upload Student Photo or Capture", type="filepath", sources=["upload", "webcam"])
                    att_btn = gr.Button("Mark Attendance", variant="primary")
                    att_output = gr.Textbox(label="Result", interactive=False, lines=5)
                    gr.Markdown("### Today's Attendance")
                    refresh_att_btn = gr.Button("Refresh Attendance List")
                    today_att_output = gr.Textbox(label="Today's Attendance", interactive=False, lines=10)
                
                # REPORTS TAB
                with gr.Tab("📊 Reports"):
                    gr.Markdown("### Generate Attendance Report")
                    report_date = gr.Textbox(label="Date (YYYY-MM-DD)", value=datetime.now().strftime("%Y-%m-%d"))
                    report_course = gr.Dropdown(label="Select Course", choices=["all"] + [f"{c['course_id']}" for c in db.get_all_courses()])
                    report_email = gr.Checkbox(label="Send emails to students", value=True)
                    report_btn = gr.Button("Generate Report", variant="primary")
                    report_output = gr.Textbox(label="Result", interactive=False)
                    report_file = gr.File(label="Download Report")
                
                # DASHBOARD TAB
                with gr.Tab("📋 Dashboard"):
                    gr.Markdown("### System Overview")
                    with gr.Row():
                        with gr.Column():
                            gr.Markdown("#### Students")
                            refresh_students_btn = gr.Button("Refresh Students List")
                            students_output = gr.Textbox(label="Registered Students (with courses)", interactive=False, lines=10)
                            del_student_id = gr.Textbox(label="Student ID to Delete")
                            del_student_btn = gr.Button("Delete Student", variant="stop")
                            del_student_output = gr.Textbox(label="Result", interactive=False)
                            
                            gr.Markdown("#### Manage Student Enrollments")
                            enroll_student_id = gr.Textbox(label="Student ID", placeholder="STU001")
                            enroll_course_id = gr.Dropdown(label="Course", choices=[c['course_id'] for c in db.get_all_courses()])
                            with gr.Row():
                                enroll_btn = gr.Button("Enroll in Course", variant="primary")
                                unenroll_btn = gr.Button("Remove from Course", variant="stop")
                            enrollment_output = gr.Textbox(label="Result", interactive=False)
                        
                        with gr.Column():
                            gr.Markdown("#### Courses")
                            refresh_courses_btn = gr.Button("Refresh Courses List")
                            courses_output = gr.Textbox(label="Available Courses", interactive=False, lines=10)
                            course_id_input = gr.Textbox(label="Course ID", placeholder="CS101")
                            course_name_input = gr.Textbox(label="Course Name", placeholder="Computer Science")
                            course_desc_input = gr.Textbox(label="Description")
                            add_course_btn = gr.Button("Add Course", variant="primary")
                            del_course_id = gr.Textbox(label="Course ID to Delete")
                            del_course_btn = gr.Button("Delete Course", variant="stop")
                            course_output = gr.Textbox(label="Result", interactive=False)
                            
                            gr.Markdown("#### Students by Course")
                            view_course_dropdown = gr.Dropdown(label="Select Course", choices=[c['course_id'] for c in db.get_all_courses()])
                            view_course_btn = gr.Button("View Enrolled Students")
                            course_students_output = gr.Textbox(label="Enrolled Students", interactive=False, lines=8)
            
        
        # Student section (separate from admin tabs)
        with student_tab:
            gr.Markdown("## 🎓 Student Portal")
            gr.Markdown("### My Attendance History")
            refresh_my_att_btn = gr.Button("Refresh My Attendance")
            my_att_output = gr.Textbox(label="My Attendance Records", interactive=False, lines=15)
    
    # ===== EVENT HANDLERS =====
    
    # Login handlers
    admin_login_btn.click(
        admin_login,
        inputs=[admin_username, admin_password],
        outputs=[admin_login_msg, login_section, main_section, admin_tabs, student_tab]
    )
    
    student_login_btn.click(
        student_login,
        inputs=[student_username, student_password],
        outputs=[student_login_msg, login_section, main_section, admin_tabs, student_tab]
    )
    
    logout_btn.click(
        logout,
        outputs=[admin_login_msg, login_section, main_section, admin_tabs, student_tab]
    )
    
    # Registration - clear all fields after success
    reg_btn.click(
        register_student,
        inputs=[reg_student_id, reg_name, reg_email, reg_password, reg_photo, reg_courses],
        outputs=[reg_output, reg_student_id, reg_name, reg_email, reg_password, reg_courses, reg_photo]
    )
    
    # Attendance - clear fields after marking
    att_btn.click(
        mark_attendance,
        inputs=[att_course, att_photo],
        outputs=[att_output, att_course, att_photo]
    )
    
    refresh_att_btn.click(
        get_today_attendance,
        outputs=today_att_output
    )
    
    # Reports
    report_btn.click(
        generate_report,
        inputs=[report_date, report_course, report_email],
        outputs=[report_output, report_file]
    )
    
    # Dashboard
    refresh_students_btn.click(get_students_list, outputs=students_output)
    refresh_courses_btn.click(get_courses_list, outputs=courses_output)
    
    add_course_btn.click(
        add_course,
        inputs=[course_id_input, course_name_input, course_desc_input],
        outputs=[course_output, course_id_input, course_name_input, course_desc_input, 
                enroll_course_id, view_course_dropdown, att_course, reg_courses]
    )
    
    del_student_btn.click(delete_student, inputs=del_student_id, outputs=del_student_output)
    
    del_course_btn.click(
        delete_course, 
        inputs=del_course_id, 
        outputs=[course_output, del_course_id, enroll_course_id, view_course_dropdown, att_course, reg_courses]
    )
    
    # Enrollment management - clear fields after operation
    enroll_btn.click(
        enroll_student, 
        inputs=[enroll_student_id, enroll_course_id], 
        outputs=[enrollment_output, enroll_student_id, enroll_course_id]
    )
    
    unenroll_btn.click(
        unenroll_student, 
        inputs=[enroll_student_id, enroll_course_id], 
        outputs=[enrollment_output, enroll_student_id, enroll_course_id]
    )
    view_course_btn.click(get_students_by_course_display, inputs=view_course_dropdown, outputs=course_students_output)
    
    # Student dashboard
    refresh_my_att_btn.click(get_student_attendance, outputs=my_att_output)

if __name__ == "__main__":
    print("=" * 60)
    print("ATTENDANCE MANAGEMENT SYSTEM - GRADIO INTERFACE")
    print("=" * 60)
    print("Starting Gradio server...")
    print("Default Admin: username=admin, password=admin123")
    print("=" * 60)
    
    # For Hugging Face Spaces deployment
    import os
    port = int(os.getenv("PORT", 7860))
    app.launch(server_name="0.0.0.0", server_port=port, share=False)
