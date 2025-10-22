from flask import Flask, render_template, redirect, request

app=Flask(__name__)

#Starting page
@app.route('/')
def home():
    return render_template('index.html')

#handles when users click "sign up" button
@app.route('/sign_up')
def sign_up():
    return render_template('register.html')

#handles when users click "sign in" button
@app.route('/sign_in', methods=['GET', 'POST'])
def sign_in():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username and password:
            #No database yet, just redirect back to home
            return redirect('/')
        else: 
            return render_template('login.html', error="Please enter both username and password")
    return render_template('login.html')

@app.route('/Parts')
def parts():
    return render_template('Parts.html')

@app.route('/Feed')
def feed():
    return render_template('Feed.html')

@app.route('/MyBuild')
def my_build():
    return render_template('MyBuild.html')
