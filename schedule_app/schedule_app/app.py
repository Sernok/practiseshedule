from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, SelectMultipleField, SubmitField
from wtforms.validators import DataRequired
from models import db, Teacher, Group, Subject, Classroom, Schedule
from config import Config
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired
from flask_wtf import FlaskForm
from datetime import datetime, date, timedelta

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

# Форма для преподавателя
class TeacherForm(FlaskForm):
    name = StringField('ФИО преподавателя', validators=[DataRequired()])
    subjects = StringField('Предметы (через запятую)', validators=[DataRequired()])
    submit = SubmitField('Сохранить')

# Форма для группы
class GroupForm(FlaskForm):
    name = StringField('Название группы', validators=[DataRequired()])
    students_count = IntegerField('Количество студентов', validators=[DataRequired()])
    submit = SubmitField('Сохранить')

# Создаем таблицы при первом запуске
with app.app_context():
    db.create_all()


# Главная страница
@app.route('/')
def index():
    return render_template('index.html')




# Страница расписания
@app.route('/schedule')
def schedule():
    schedules = Schedule.query.order_by(Schedule.day_of_week, Schedule.time_slot).all()
    return render_template('schedule.html', schedules=schedules)


@app.route('/add_schedule', methods=['GET', 'POST'])
def add_schedule():
    if request.method == 'POST':
        try:
            # Получаем данные из формы
            start_date_str = request.form.get('start_date')
            end_date_str = request.form.get('end_date')
            selected_days = request.form.getlist('days')
            selected_lessons = request.form.getlist('lessons')
            group_id = request.form.get('group')
            subject_id = request.form.get('subject')
            classroom_id = request.form.get('classroom')

            # Проверка обязательных полей
            if not all([start_date_str, end_date_str, selected_days,
                        selected_lessons, group_id, subject_id, classroom_id]):
                flash('Заполните все обязательные поля!', 'error')
                return redirect(url_for('add_schedule'))

            # Преобразуем даты
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()

            # Словарь для соответствия номеров дней и их названий
            day_names = {
                1: 'monday',
                2: 'tuesday',
                3: 'wednesday',
                4: 'thursday',
                5: 'friday',
                6: 'saturday'
            }

            # Словарь для временных слотов
            time_slots = {
                1: '08:30-10:05',
                2: '10:20-11:55',
                3: '12:20-13:55',
                4: '14:05-15:40',
                5: '15:55-18:30',
                6: '18:40-19:20',
                7: '19:30-20:50'
            }

            # Генерируем все даты в диапазоне
            delta = end_date - start_date
            dates_in_range = [start_date + timedelta(days=i) for i in range(delta.days + 1)]

            # Создаем записи расписания
            for date in dates_in_range:
                weekday = date.isoweekday()  # 1-пн, 7-вс

                if str(weekday) in selected_days:
                    for lesson_num in selected_lessons:
                        lesson_num = int(lesson_num)

                        # Проверка на конфликты
                        conflict = Schedule.query.filter_by(
                            date=date,
                            time_slot=time_slots[lesson_num],
                            classroom_id=classroom_id
                        ).first()

                        if conflict:
                            flash(f'Конфликт: {date} {time_slots[lesson_num]} аудитория занята', 'error')
                            continue

                        # Создаем запись
                        new_schedule = Schedule(
                            date=date,
                            day_of_week=day_names[weekday],
                            time_slot=time_slots[lesson_num],
                            group_id=group_id,
                            subject_id=subject_id,
                            classroom_id=classroom_id
                        )
                        db.session.add(new_schedule)

            db.session.commit()
            flash('Расписание успешно создано!', 'success')
            return redirect(url_for('schedule'))

        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка: {str(e)}', 'error')
            return redirect(url_for('add_schedule'))

    # GET-запрос
    groups = Group.query.all()
    subjects = Subject.query.all()
    classrooms = Classroom.query.all()
    return render_template('add_schedule.html',
                           groups=groups,
                           subjects=subjects,
                           classrooms=classrooms)



@app.route('/teachers')
def teachers():
    teachers = Teacher.query.all()
    form = TeacherForm()
    return render_template('teachers.html', teachers=teachers, form=form)


@app.route('/add_teacher', methods=['POST'])
def add_teacher():
    form = TeacherForm()
    if form.validate_on_submit():
        name = form.name.data
        subject_names = [s.strip() for s in form.subjects.data.split(',') if s.strip()]

        new_teacher = Teacher(name=name)

        for subj_name in subject_names:
            subject = Subject.query.filter_by(name=subj_name).first()
            if not subject:
                subject = Subject(name=subj_name)
                db.session.add(subject)
            new_teacher.subjects.append(subject)

        db.session.add(new_teacher)
        db.session.commit()
        flash('Преподаватель успешно добавлен!', 'success')
        return redirect(url_for('teachers'))

    # Если форма не прошла валидацию
    teachers = Teacher.query.all()
    return render_template('teachers.html', teachers=teachers, form=form)


@app.route('/teacher/edit/<int:id>', methods=['GET', 'POST'])
def edit_teacher(id):
    teacher = Teacher.query.get_or_404(id)
    form = TeacherForm(obj=teacher)

    if request.method == 'GET':
        form.subjects.data = ', '.join([s.name for s in teacher.subjects])

    if form.validate_on_submit():
        teacher.name = form.name.data
        teacher.subjects = []

        for subj_name in [s.strip() for s in form.subjects.data.split(',') if s.strip()]:
            subject = Subject.query.filter_by(name=subj_name).first()
            if not subject:
                subject = Subject(name=subj_name)
                db.session.add(subject)
            teacher.subjects.append(subject)

        db.session.commit()
        flash('Изменения сохранены!', 'success')
        return redirect(url_for('teachers'))

    teachers = Teacher.query.all()
    return render_template('teachers.html', teachers=teachers, form=form, teacher=teacher)


@app.route('/teacher/delete/<int:id>', methods=['POST'])
def delete_teacher(id):
    teacher = Teacher.query.get_or_404(id)
    db.session.delete(teacher)
    db.session.commit()
    flash('Преподаватель удален', 'success')
    return redirect(url_for('teachers'))


# Маршруты для групп
@app.route('/groups')
def groups():
    groups = Group.query.all()
    return render_template('groups.html', groups=groups)


@app.route('/group/add', methods=['GET', 'POST'])
def add_group():
    form = GroupForm()

    if form.validate_on_submit():
        group = Group(
            name=form.name.data,
            students_count=form.students_count.data
        )
        db.session.add(group)
        db.session.commit()
        flash('Группа добавлена', 'success')
        return redirect(url_for('groups'))

    return render_template('groups.html', form=form)


@app.route('/group/edit/<int:id>', methods=['GET', 'POST'])
def edit_group(id):
    group = Group.query.get_or_404(id)
    form = GroupForm(obj=group)

    if form.validate_on_submit():
        form.populate_obj(group)
        db.session.commit()
        flash('Изменения сохранены', 'success')
        return redirect(url_for('groups'))

    return render_template('groups.html', form=form, group=group)


@app.route('/group/delete/<int:id>', methods=['POST'])
def delete_group(id):
    group = Group.query.get_or_404(id)
    db.session.delete(group)
    db.session.commit()
    flash('Группа удалена', 'success')
    return redirect(url_for('groups'))


# Форма для аудитории
class ClassroomForm(FlaskForm):
    number = StringField('Номер аудитории', validators=[DataRequired()])
    building = StringField('Корпус', validators=[DataRequired()])
    floor = IntegerField('Этаж', validators=[DataRequired()])
    capacity = IntegerField('Вместимость')
    description = StringField('Описание')
    submit = SubmitField('Сохранить')


# Маршруты для аудиторий
@app.route('/classrooms')
def classrooms():
    rooms = Classroom.query.all()
    form = ClassroomForm()
    return render_template('classrooms.html', classrooms=rooms, classroom_form=form)


@app.route('/classroom/add', methods=['POST'])
def add_classroom():
    form = ClassroomForm()
    if form.validate_on_submit():
        room = Classroom(
            number=form.number.data,
            building=form.building.data,
            floor=form.floor.data,
            capacity=form.capacity.data,
            description=form.description.data
        )
        db.session.add(room)
        db.session.commit()
        flash('Аудитория добавлена', 'success')
    return redirect(url_for('classrooms'))


@app.route('/classroom/edit/<int:id>', methods=['POST'])
def edit_classroom(id):
    room = Classroom.query.get_or_404(id)
    room.number = request.form['number']
    room.building = request.form['building']
    room.floor = request.form['floor']
    room.capacity = request.form['capacity'] or None
    room.description = request.form['description'] or None
    db.session.commit()
    flash('Аудитория обновлена', 'success')
    return redirect(url_for('classrooms'))


@app.route('/classroom/delete/<int:id>', methods=['POST'])
def delete_classroom(id):
    room = Classroom.query.get_or_404(id)
    db.session.delete(room)
    db.session.commit()
    flash('Аудитория удалена', 'success')
    return redirect(url_for('classrooms'))


# Маршруты для управления предметами преподавателя
@app.route('/teacher/<int:teacher_id>/subjects')
def get_teacher_subjects(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    subjects = [{'id': s.id, 'name': s.name, 'code': s.code} for s in teacher.subjects]
    return jsonify({'subjects': subjects})


@app.route('/teacher/update_subjects', methods=['POST'])
def update_teacher_subjects():
    teacher_id = request.form['teacher_id']
    teacher = Teacher.query.get_or_404(teacher_id)

    # Очищаем текущие предметы
    for subject in teacher.subjects:
        subject.teacher = None

    # Обрабатываем новые предметы
    subjects_data = request.form.getlist('subjects')
    for subject_str in subjects_data:
        subject_data = eval(subject_str)  # Преобразуем строку в словарь

        if 'id' in subject_data:
            # Обновляем существующий предмет
            subject = Subject.query.get(subject_data['id'])
            if subject:
                subject.name = subject_data['name']
                subject.code = subject_data.get('code', '')
                subject.teacher = teacher
        elif subject_data['name']:
            # Создаем новый предмет
            subject = Subject(
                name=subject_data['name'],
                code=subject_data.get('code', ''),
                teacher_id=teacher_id
            )
            db.session.add(subject)

    db.session.commit()
    flash('Предметы преподавателя обновлены', 'success')
    return redirect(url_for('teachers'))


@app.route('/edit_schedule/<int:id>', methods=['GET', 'POST'])
def edit_schedule(id):
    schedule = Schedule.query.get_or_404(id)

    if request.method == 'POST':
        try:
            # Получаем обновленные данные
            date_str = request.form.get('date')
            time_slot = request.form.get('time_slot')
            group_id = request.form.get('group')
            subject_id = request.form.get('subject')
            classroom_id = request.form.get('classroom')

            # Проверяем обязательные поля
            if not all([date_str, time_slot, group_id, subject_id, classroom_id]):
                flash('Все поля обязательны для заполнения!', 'error')
                return redirect(url_for('edit_schedule', id=id))

            # Преобразуем дату
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
            day_of_week = date.strftime('%A').lower()  # 'monday', 'tuesday' и т.д.

            # Проверяем конфликты (исключая текущую запись)
            conflict = Schedule.query.filter(
                Schedule.date == date,
                Schedule.time_slot == time_slot,
                Schedule.classroom_id == classroom_id,
                Schedule.id != id
            ).first()

            if conflict:
                flash('Аудитория уже занята в это время!', 'error')
                return redirect(url_for('edit_schedule', id=id))

            # Обновляем запись
            schedule.date = date
            schedule.day_of_week = day_of_week
            schedule.time_slot = time_slot
            schedule.group_id = group_id
            schedule.subject_id = subject_id
            schedule.classroom_id = classroom_id

            db.session.commit()
            flash('Занятие успешно обновлено!', 'success')
            return redirect(url_for('schedule'))

        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при обновлении: {str(e)}', 'error')
            return redirect(url_for('edit_schedule', id=id))

    # GET запрос - показываем форму редактирования
    groups = Group.query.all()
    subjects = Subject.query.all()
    classrooms = Classroom.query.all()

    return render_template('edit_schedule.html',
                           schedule=schedule,
                           groups=groups,
                           subjects=subjects,
                           classrooms=classrooms)


@app.route('/delete_schedule/<int:id>', methods=['POST'])
def delete_schedule(id):
    try:
        schedule = Schedule.query.get_or_404(id)
        db.session.delete(schedule)
        db.session.commit()
        flash('Занятие успешно удалено!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при удалении: {str(e)}', 'error')

    return redirect(url_for('schedule'))


if __name__ == '__main__':
    app.run(debug=True)