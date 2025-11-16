"""
Email service using yagmail - Confirmed working
"""
import os
from dotenv import load_dotenv

load_dotenv()

class EmailService:
    def __init__(self):
        self.email_user = os.getenv('EMAIL_USER', '')
        self.email_password = os.getenv('EMAIL_PASSWORD', '')
        self.enabled = bool(self.email_user and self.email_password)
        
        if self.enabled:
            print(f"✅ Email service enabled for: {self.email_user}")
        else:
            print("⚠️  Email service disabled - credentials not configured")
    
    def send_attendance_report(self, to_email, student_name, date, status, attachment_path=None):
        """Send attendance report to student"""
        if not self.enabled:
            print(f"📧 Email not configured. Would send to: {to_email}")
            return False
        
        try:
            import yagmail
            
            # Create yagmail instance
            yag = yagmail.SMTP(self.email_user, self.email_password)
            
            subject = f'Attendance Report - {date}'
            
            body = f"""
Dear {student_name},

Your attendance has been recorded successfully!

📅 Date: {date}
✅ Status: {status}

This is an automated notification from the Attendance Management System.

Best regards,
Attendance Management System
            """
            
            # Prepare attachments
            attachments = []
            if attachment_path and os.path.exists(attachment_path):
                attachments.append(attachment_path)
            
            # Send email
            if attachments:
                yag.send(
                    to=to_email,
                    subject=subject,
                    contents=body,
                    attachments=attachments
                )
            else:
                yag.send(
                    to=to_email,
                    subject=subject,
                    contents=body
                )
            
            print(f"✅ Email sent to: {to_email}")
            return True
            
        except Exception as e:
            print(f"❌ Error sending email to {to_email}: {str(e)}")
            return False
    
    def send_bulk_attendance_reports(self, students_data, date, attachment_path=None):
        """Send attendance reports to multiple students"""
        if not self.enabled:
            print(f"📧 Email not configured. Would send to {len(students_data)} students")
            return []
        
        results = []
        success_count = 0
        
        for student in students_data:
            success = self.send_attendance_report(
                student['email'],
                student['name'],
                date,
                student.get('status', 'present'),
                attachment_path
            )
            
            results.append({
                'email': student['email'],
                'success': success
            })
            
            if success:
                success_count += 1
        
        print(f"📧 Bulk email: {success_count}/{len(students_data)} sent successfully")
        return results
    
    def send_test_email(self, to_email):
        """Send a test email to verify configuration"""
        if not self.enabled:
            return False, "Email credentials not configured"
        
        try:
            import yagmail
            
            yag = yagmail.SMTP(self.email_user, self.email_password)
            
            subject = "Test Email - Attendance System"
            body = """
Hello!

This is a test email from the Attendance Management System.

If you received this, your email configuration is working correctly! ✅

Best regards,
Attendance System
            """
            
            yag.send(
                to=to_email,
                subject=subject,
                contents=body
            )
            
            return True, f"Test email sent to {to_email}"
            
        except Exception as e:
            return False, f"Error: {str(e)}"
