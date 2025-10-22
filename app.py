from flask import Flask, render_template, redirect, request

app=Flask(__name__)

#Starting page
@app.route('/')
def home():
    return render_template('index.html')

#handles when users click "sign up" button
@app.route('/register')
def register():
    return render_template('register.html')

#handles when users click "sign in" button
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username and password:
            #No database yet, just redirect back to home
            return redirect('/')
        else: 
            return render_template('login.html', error="Please enter both username and password")
    return render_template('login.html')

@app.route('/parts')
def parts():
    return render_template('parts.html')

@app.route('/feed')
def feed():
    return render_template('feed.html')

@app.route('/my_build')
def my_build():
    return render_template('my_build.html')
