import pandas as pd
from datetime import datetime
import os

class ReportGenerator:
    def __init__(self, reports_folder='reports'):
        self.reports_folder = reports_folder
        os.makedirs(reports_folder, exist_ok=True)
    
    def generate_attendance_report(self, attendance_records, all_students, date_str, course_name='All Courses'):
        """
        Generate Excel report with attendance data
        """
        # Create a set of present student IDs
        present_ids = {record['student_id'] for record in attendance_records}
        
        # Prepare data for all students
        report_data = []
        for student in all_students:
            status = 'Present' if student['student_id'] in present_ids else 'Absent'
            timestamp = ''
            
            if status == 'Present':
                # Find timestamp
                for record in attendance_records:
                    if record['student_id'] == student['student_id']:
                        timestamp = record['timestamp'].strftime('%H:%M:%S')
                        break
            
            report_data.append({
                'Student ID': student['student_id'],
                'Name': student['name'],
                'Email': student['email'],
                'Status': status,
                'Time': timestamp
            })
        
        # Create DataFrame
        df = pd.DataFrame(report_data)
        
        # Calculate statistics
        total_students = len(all_students)
        present_count = len(present_ids)
        absent_count = total_students - present_count
        attendance_percentage = (present_count / total_students * 100) if total_students > 0 else 0
        
        # Generate filename
        course_suffix = course_name.replace(' ', '_') if course_name != 'All Courses' else 'all'
        filename = f"attendance_{date_str}_{course_suffix}.xlsx"
        filepath = os.path.join(self.reports_folder, filename)
        
        # Write to Excel with formatting
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # Write main data
            df.to_excel(writer, sheet_name='Attendance', index=False)
            
            # Write summary
            summary_df = pd.DataFrame({
                'Metric': ['Date', 'Course', 'Total Students', 'Present', 'Absent', 'Attendance %'],
                'Value': [date_str, course_name, total_students, present_count, absent_count, f'{attendance_percentage:.2f}%']
            })
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Auto-adjust column widths
            for sheet_name in writer.sheets:
                worksheet = writer.sheets[sheet_name]
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(cell.value)
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
        
        return filepath
