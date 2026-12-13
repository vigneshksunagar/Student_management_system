CREATE DATABASE IF NOT EXISTS student_db;
USE student_db;

CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usn VARCHAR(32) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    department VARCHAR(64) NOT NULL,
    email VARCHAR(160) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS attendance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    attendance_date DATE NOT NULL,
    status ENUM('Present', 'Absent') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_student_date (student_id, attendance_date),
    CONSTRAINT fk_attendance_student
        FOREIGN KEY (student_id) REFERENCES students(id)
        ON DELETE CASCADE
);

INSERT IGNORE INTO students (id, usn, name, department, email) VALUES
    (101, '1MS21CS101', 'Rahul', 'CSE', 'rahul@college.edu'),
    (102, '1MS21EC102', 'Priya', 'ECE', 'priya@college.edu'),
    (103, '1MS21IS103', 'Arjun', 'ISE', 'arjun@college.edu');

INSERT IGNORE INTO attendance (student_id, attendance_date, status) VALUES
    (101, CURDATE(), 'Present'),
    (102, CURDATE(), 'Present'),
    (103, CURDATE(), 'Absent');
