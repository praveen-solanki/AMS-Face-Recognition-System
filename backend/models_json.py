"""
Simple JSON-based database for demo purposes
No MongoDB required
"""
import json
import os
from datetime import datetime

class Database:
    def __init__(self, data_folder='data'):
        self.data_folder = data_folder
        os.makedirs(data_folder, exist_ok=True)
        self.students_file = os.path.join(data_folder, 'students.json')
        self.attendance_file = os.path.join(data_folder, 'attendance.json')
        self.admins_file = os.path.join(data_folder, 'admins.json')
        self._init_files()
    
    def _init_files(self):
        """Initialize JSON files if they don't exist"""
        if not os.path.exists(self.students_file):
            with open(self.students_file, 'w') as f:
                json.dump([], f)
        
        if not os.path.exists(self.attendance_file):
            with open(self.attendance_file, 'w') as f:
                json.dump([], f)
        
        if not os.path.exists(self.admins_file):
            with open(self.admins_file, 'w') as f:
                json.dump([], f)
    
    def _read_students(self):
        """Read students from JSON file"""
        with open(self.students_file, 'r') as f:
            return json.load(f)
    
    def _write_students(self, students):
        """Write students to JSON file"""
        with open(self.students_file, 'w') as f:
            json.dump(students, f, indent=2)
    
    def _read_attendance(self):
        """Read attendance from JSON file"""
        with open(self.attendance_file, 'r') as f:
            return json.load(f)
    
    def _write_attendance(self, attendance):
        """Write attendance to JSON file"""
        with open(self.attendance_file, 'w') as f:
            json.dump(attendance, f, indent=2)
    
    def add_student(self, student_id, name, email, face_encoding, password=None):
        """Add a new student"""
        students = self._read_students()
        
        # Check if student already exists
        if any(s['student_id'] == student_id for s in students):
            raise ValueError("Student ID already exists")
        
        student = {
            "student_id": student_id,
            "name": name,
            "email": email,
            "face_encoding": face_encoding.tolist() if hasattr(face_encoding, 'tolist') else list(face_encoding),
            "password": password,
            "created_at": datetime.now().isoformat()
        }
        
        students.append(student)
        self._write_students(students)
        return {"inserted_id": student_id}
    
    def get_all_students(self):
        """Retrieve all students"""
        students = self._read_students()
        # Convert created_at string back to datetime for template compatibility
        for student in students:
            if 'created_at' in student and isinstance(student['created_at'], str):
                try:
                    student['created_at'] = datetime.fromisoformat(student['created_at'])
                except:
                    student['created_at'] = datetime.now()
        return students
    
    def get_student_by_id(self, student_id):
        """Get student by ID"""
        students = self._read_students()
        for student in students:
            if student['student_id'] == student_id:
                if 'created_at' in student and isinstance(student['created_at'], str):
                    try:
                        student['created_at'] = datetime.fromisoformat(student['created_at'])
                    except:
                        student['created_at'] = datetime.now()
                return student
        return None
    
    def mark_attendance(self, student_id, name, timestamp=None):
        """Mark attendance for a student"""
        if timestamp is None:
            timestamp = datetime.now()
        
        date_str = timestamp.strftime("%Y-%m-%d")
        
        attendance_records = self._read_attendance()
        
        # Check if already marked today
        existing = next((r for r in attendance_records 
                        if r['student_id'] == student_id and r['date'] == date_str), None)
        
        if existing:
            return {"status": "already_marked", "record": existing}
        
        record = {
            "student_id": student_id,
            "name": name,
            "date": date_str,
            "timestamp": timestamp.isoformat(),
            "status": "present"
        }
        
        attendance_records.append(record)
        self._write_attendance(attendance_records)
        return {"status": "success", "record": record}
    
    def get_attendance_by_date(self, date_str):
        """Get all attendance records for a specific date"""
        attendance_records = self._read_attendance()
        results = [r for r in attendance_records if r['date'] == date_str]
        
        # Convert timestamp string back to datetime
        for record in results:
            if 'timestamp' in record and isinstance(record['timestamp'], str):
                try:
                    record['timestamp'] = datetime.fromisoformat(record['timestamp'])
                except:
                    record['timestamp'] = datetime.now()
        
        return results
    
    def get_student_attendance_history(self, student_id):
        """Get attendance history for a student"""
        attendance_records = self._read_attendance()
        results = [r for r in attendance_records if r['student_id'] == student_id]
        
        # Convert timestamp and sort
        for record in results:
            if 'timestamp' in record and isinstance(record['timestamp'], str):
                try:
                    record['timestamp'] = datetime.fromisoformat(record['timestamp'])
                except:
                    record['timestamp'] = datetime.now()
        
        # Sort by date descending
        results.sort(key=lambda x: x['date'], reverse=True)
        return results

    
    # Admin management methods
    def _read_admins(self):
        """Read admins from JSON file"""
        with open(self.admins_file, 'r') as f:
            return json.load(f)
    
    def _write_admins(self, admins):
        """Write admins to JSON file"""
        with open(self.admins_file, 'w') as f:
            json.dump(admins, f, indent=2)
    
    def add_admin(self, username, password_hash, email):
        """Add a new admin"""
        admins = self._read_admins()
        
        # Check if admin already exists
        if any(a['username'] == username for a in admins):
            raise ValueError("Admin username already exists")
        
        admin = {
            "username": username,
            "password": password_hash,
            "email": email,
            "created_at": datetime.now().isoformat()
        }
        
        admins.append(admin)
        self._write_admins(admins)
        return {"username": username}
    
    def get_admin(self, username):
        """Get admin by username"""
        admins = self._read_admins()
        for admin in admins:
            if admin['username'] == username:
                return admin
        return None
    
    def get_all_admins(self):
        """Get all admins"""
        return self._read_admins()
    
    def update_admin_password(self, username, new_password_hash):
        """Update admin password"""
        admins = self._read_admins()
        for admin in admins:
            if admin['username'] == username:
                admin['password'] = new_password_hash
                admin['password_updated_at'] = datetime.now().isoformat()
                self._write_admins(admins)
                return True
        return False
    
    def delete_admin(self, username):
        """Delete an admin"""
        admins = self._read_admins()
        admins = [a for a in admins if a['username'] != username]
        self._write_admins(admins)
        return True

    
    # Course management methods
    def _read_courses(self):
        """Read courses from JSON file"""
        courses_file = os.path.join(self.data_folder, 'courses.json')
        if not os.path.exists(courses_file):
            with open(courses_file, 'w') as f:
                json.dump([], f)
        with open(courses_file, 'r') as f:
            return json.load(f)
    
    def _write_courses(self, courses):
        """Write courses to JSON file"""
        courses_file = os.path.join(self.data_folder, 'courses.json')
        with open(courses_file, 'w') as f:
            json.dump(courses, f, indent=2)
    
    def add_course(self, course_id, course_name, description=''):
        """Add a new course"""
        courses = self._read_courses()
        if any(c['course_id'] == course_id for c in courses):
            raise ValueError("Course ID already exists")
        
        course = {
            "course_id": course_id,
            "course_name": course_name,
            "description": description,
            "created_at": datetime.now().isoformat()
        }
        courses.append(course)
        self._write_courses(courses)
        return course
    
    def get_all_courses(self):
        """Get all courses"""
        return self._read_courses()
    
    def get_course(self, course_id):
        """Get course by ID"""
        courses = self._read_courses()
        for course in courses:
            if course['course_id'] == course_id:
                return course
        return None
    
    def delete_course(self, course_id):
        """Delete a course and remove all students from it"""
        # Remove course from all students
        students = self._read_students()
        for student in students:
            if 'courses' in student and course_id in student['courses']:
                student['courses'].remove(course_id)
        self._write_students(students)
        
        # Delete the course
        courses = self._read_courses()
        courses = [c for c in courses if c['course_id'] != course_id]
        self._write_courses(courses)
        return True
    
    def delete_student(self, student_id):
        """Delete a student and their attendance records"""
        students = self._read_students()
        students = [s for s in students if s['student_id'] != student_id]
        self._write_students(students)
        
        # Also delete attendance records
        attendance = self._read_attendance()
        attendance = [a for a in attendance if a['student_id'] != student_id]
        self._write_attendance(attendance)
        return True
    
    def mark_attendance_with_course(self, student_id, name, course_id, timestamp=None):
        """Mark attendance for a student in a specific course"""
        if timestamp is None:
            timestamp = datetime.now()
        
        date_str = timestamp.strftime("%Y-%m-%d")
        
        attendance_records = self._read_attendance()
        
        # Check if already marked for this course today
        existing = next((r for r in attendance_records 
                        if r['student_id'] == student_id 
                        and r['date'] == date_str 
                        and r.get('course_id') == course_id), None)
        
        if existing:
            return {"status": "already_marked", "record": existing}
        
        record = {
            "student_id": student_id,
            "name": name,
            "course_id": course_id,
            "date": date_str,
            "timestamp": timestamp.isoformat(),
            "status": "present"
        }
        
        attendance_records.append(record)
        self._write_attendance(attendance_records)
        return {"status": "success", "record": record}
    
    def get_attendance_by_date_and_course(self, date_str, course_id=None):
        """Get attendance records for a specific date and optionally course"""
        attendance_records = self._read_attendance()
        
        if course_id:
            results = [r for r in attendance_records 
                      if r['date'] == date_str and r.get('course_id') == course_id]
        else:
            results = [r for r in attendance_records if r['date'] == date_str]
        
        # Convert timestamp string back to datetime
        for record in results:
            if 'timestamp' in record and isinstance(record['timestamp'], str):
                try:
                    record['timestamp'] = datetime.fromisoformat(record['timestamp'])
                except:
                    record['timestamp'] = datetime.now()
        
        return results

    
    # Course enrollment methods
    def enroll_student_in_course(self, student_id, course_id):
        """Enroll a student in a course"""
        students = self._read_students()
        for student in students:
            if student['student_id'] == student_id:
                if 'courses' not in student:
                    student['courses'] = []
                if course_id not in student['courses']:
                    student['courses'].append(course_id)
                    self._write_students(students)
                    return True
        return False
    
    def unenroll_student_from_course(self, student_id, course_id):
        """Remove a student from a course"""
        students = self._read_students()
        for student in students:
            if student['student_id'] == student_id:
                if 'courses' in student and course_id in student['courses']:
                    student['courses'].remove(course_id)
                    self._write_students(students)
                    return True
        return False
    
    def get_students_by_course(self, course_id):
        """Get all students enrolled in a specific course"""
        students = self._read_students()
        enrolled = []
        for student in students:
            if 'courses' in student and course_id in student['courses']:
                enrolled.append(student)
        return enrolled
    
    def get_student_courses(self, student_id):
        """Get all courses a student is enrolled in"""
        student = self.get_student_by_id(student_id)
        if student and 'courses' in student:
            return student['courses']
        return []
