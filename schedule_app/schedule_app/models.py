from flask_sqlalchemy import SQLAlchemy
from datetime import time

db = SQLAlchemy()


class Teacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    subjects = db.relationship('Subject', backref='teacher', lazy=True)


class Group(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    students_count = db.Column(db.Integer)


class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20))  # Код предмета (например "МАТ-101")
    teacher_id = db.Column(db.Integer, db.ForeignKey('teacher.id'))

class Classroom(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.String(20), unique=True, nullable=False)
    floor = db.Column(db.Integer, nullable=False)
    building = db.Column(db.String(10), nullable=False)
    capacity = db.Column(db.Integer)
    description = db.Column(db.String(200))

class Schedule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)  # Конкретная дата
    day_of_week = db.Column(db.String(10), nullable=False)  # 'monday', 'tuesday' и т.д.
    time_slot = db.Column(db.String(20), nullable=False)  # '08:30-10:05'

    # Внешние ключи
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    classroom_id = db.Column(db.Integer, db.ForeignKey('classroom.id'), nullable=False)

    # Связи
    group = db.relationship('Group', backref='schedules')
    subject = db.relationship('Subject', backref='schedules')
    classroom = db.relationship('Classroom', backref='schedules')