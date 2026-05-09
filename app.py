
from flask import Flask, render_template, request, redirect, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO, emit
from datetime import datetime
import pandas as pd
import numpy as np

app = Flask(__name__)
app.secret_key = "secretkey"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tasks.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
socketio = SocketIO(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    description = db.Column(db.String(500))
    priority = db.Column(db.String(50))
    status = db.Column(db.String(50))
    created_date = db.Column(db.DateTime, default=datetime.utcnow)

@app.route('/')
def home():
    if 'user' not in session:
        return redirect('/login')

    tasks = Task.query.all()

    total_tasks = len(tasks)
    completed_tasks = len([t for t in tasks if t.status == "Completed"])
    pending_tasks = total_tasks - completed_tasks

    completion_percentage = 0
    if total_tasks > 0:
        completion_percentage = np.round((completed_tasks / total_tasks) * 100, 2)

    analytics = {
        "total": total_tasks,
        "completed": completed_tasks,
        "pending": pending_tasks,
        "percentage": completion_percentage
    }

    return render_template('index.html', tasks=tasks, analytics=analytics)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user = User(
            username=request.form['username'],
            password=request.form['password']
        )
        db.session.add(user)
        db.session.commit()
        return redirect('/login')

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(
            username=request.form['username'],
            password=request.form['password']
        ).first()

        if user:
            session['user'] = user.username
            return redirect('/')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/login')

@app.route('/add_task', methods=['POST'])
def add_task():
    task = Task(
        title=request.form['title'],
        description=request.form['description'],
        priority=request.form['priority'],
        status=request.form['status']
    )
    db.session.add(task)
    db.session.commit()

    socketio.emit('task_update', {'message': 'New task added!'})

    return redirect('/')

@app.route('/delete_task/<int:id>')
def delete_task(id):
    task = Task.query.get(id)
    db.session.delete(task)
    db.session.commit()

    socketio.emit('task_update', {'message': 'Task deleted!'})

    return redirect('/')

@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    tasks = Task.query.all()
    data = []

    for task in tasks:
        data.append({
            "title": task.title,
            "description": task.description,
            "priority": task.priority,
            "status": task.status
        })

    return jsonify(data)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    socketio.run(app, debug=True)
