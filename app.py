from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import requests
import os
import time
import threading
import random
import string
from datetime import datetime
from threading import Event

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')

# Configuration
APPROVAL_APP_URL = os.environ.get('APPROVAL_APP_URL', 'http://localhost:5001/check_key')

# Global variables for tasks
active_tasks = {}
task_threads = {}
stop_events = {}

# Headers for Facebook API requests
headers = {
    'Connection': 'keep-alive',
    'Cache-Control': 'max-age=0',
    'Upgrade-Insecure-Requests': '1',
    'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/56.0.2924.76 Safari/537.36',
    'user-agent': 'Mozilla/5.0 (Linux; Android 11; TECNO CE7j) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/101.0.4951.40 Mobile Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    'Accept-Encoding': 'gzip, deflate',
    'Accept-Language': 'en-US,en;q=0.9,fr;q=0.8',
    'referer': 'www.google.com'
}

@app.route('/')
def welcome():
    """Welcome page with animation"""
    return render_template('welcome.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login with access key verification"""
    if request.method == 'POST':
        user_key = request.form.get('key', '').strip()
        
        if not user_key:
            flash('Please enter your access key', 'error')
            return render_template('login.html')
        
        try:
            # Check key with approval system
            response = requests.post(APPROVAL_APP_URL, json={'key': user_key}, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'approved':
                    session['user_key'] = user_key
                    session['username'] = data.get('username', 'User')
                    session['logged_in'] = True
                    flash(f'Welcome {session["username"]}!', 'success')
                    return redirect(url_for('dashboard'))
                else:
                    flash('Your key is not approved yet. Please contact admin.', 'error')
            else:
                error_msg = response.json().get('message', 'Invalid key')
                flash(error_msg, 'error')
                
        except requests.exceptions.RequestException as e:
            flash('Unable to verify key. Please try again later.', 'error')
        except Exception as e:
            flash('An error occurred. Please try again.', 'error')
    
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    """Main dashboard with all tools"""
    if not session.get('logged_in'):
        flash('Please login first', 'error')
        return redirect(url_for('login'))
    
    return render_template('dashboard.html', username=session.get('username', 'User'))

# POST CONVO FUNCTIONALITY
def post_comment_worker(method, thread_id, hater_name, credentials, comments, time_interval, task_id):
    """Worker function for posting comments on Facebook posts"""
    try:
        stop_event = stop_events[task_id]
        num_comments = len(comments)
        num_credentials = len(credentials)
        
        while not stop_event.is_set():
            for comment_index in range(num_comments):
                if stop_event.is_set():
                    break
                    
                credential_index = comment_index % num_credentials
                credential = credentials[credential_index]
                
                post_url = f'https://graph.facebook.com/v15.0/{thread_id}/comments'
                parameters = {'message': hater_name + ' ' + comments[comment_index].strip()}
                
                try:
                    if method == 'token':
                        parameters['access_token'] = credential
                        response = requests.post(post_url, json=parameters, headers=headers)
                    else:  # cookies method
                        headers_copy = headers.copy()
                        headers_copy['Cookie'] = credential
                        response = requests.post(post_url, data=parameters, headers=headers_copy)

                    current_time = time.strftime("%Y-%m-%d %I:%M:%S %p")
                    if response.ok:
                        print(f"[+] Comment No. {comment_index + 1} Post Id {post_url} Credential No. {credential_index + 1}: {hater_name} {comments[comment_index].strip()}")
                        print(f"  - Time: {current_time}")
                    else:
                        print(f"[x] Failed to send Comment No. {comment_index + 1} Post Id {post_url} Credential No. {credential_index + 1}: {hater_name} {comments[comment_index].strip()}")
                        print(f"  - Time: {current_time}")
                    
                    time.sleep(time_interval)
                    
                except Exception as e:
                    print(f"Error sending comment: {str(e)}")
                    time.sleep(30)
                    
    except Exception as e:
        print(f"Post comment worker error: {str(e)}")
    finally:
        if task_id in active_tasks:
            del active_tasks[task_id]
        if task_id in task_threads:
            del task_threads[task_id]
        if task_id in stop_events:
            del stop_events[task_id]

@app.route('/post_convo', methods=['GET', 'POST'])
def post_convo():
    """Post Convo tool - for commenting on Facebook posts"""
    if not session.get('logged_in'):
        flash('Please login first', 'error')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'start':
            method = request.form.get('method')
            thread_id = request.form.get('threadId', '').strip()
            hater_name = request.form.get('kidx', '').strip()
            time_interval = int(request.form.get('time', 20))
            
            # Get credentials based on method
            if method == 'token':
                token_file = request.files.get('tokenFile')
                if token_file:
                    credentials = token_file.read().decode().strip().splitlines()
                else:
                    flash('Please upload token file', 'error')
                    return redirect(url_for('post_convo'))
            else:  # cookies
                cookies_file = request.files.get('cookiesFile')
                if cookies_file:
                    credentials = cookies_file.read().decode().strip().splitlines()
                else:
                    flash('Please upload cookies file', 'error')
                    return redirect(url_for('post_convo'))
            
            # Get comments
            comments_file = request.files.get('commentsFile')
            if comments_file:
                comments = comments_file.read().decode().strip().splitlines()
            else:
                flash('Please upload comments file', 'error')
                return redirect(url_for('post_convo'))
            
            # Validate inputs
            if not thread_id or not hater_name or not credentials or not comments:
                flash('Please fill all required fields', 'error')
                return redirect(url_for('post_convo'))
            
            # Generate task ID
            task_id = ''.join(random.choices(string.ascii_letters + string.digits, k=20))
            
            # Start post commenting task
            active_tasks[task_id] = True
            stop_events[task_id] = Event()
            thread = threading.Thread(
                target=post_comment_worker,
                args=(method, thread_id, hater_name, credentials, comments, time_interval, task_id)
            )
            task_threads[task_id] = thread
            thread.start()
            
            flash(f'Post commenting started! Task ID: {task_id}', 'success')
            return render_template('post_convo.html',
                                 username=session.get('username', 'User'),
                                 task_id=task_id,
                                 active_tasks=active_tasks)
        
        elif action == 'stop':
            task_id = request.form.get('taskId', '').strip()
            
            if task_id in stop_events:
                stop_events[task_id].set()
                flash(f'Task {task_id} stopped successfully', 'success')
            else:
                flash('Task ID not found', 'error')
    
    return render_template('post_convo.html',
                         username=session.get('username', 'User'),
                         active_tasks=active_tasks)

# GC CONVO FUNCTIONALITY
def gc_message_worker(access_tokens, thread_id, hater_name, time_interval, messages, task_id):
    """Worker function for sending messages to Facebook group conversations"""
    try:
        stop_event = stop_events[task_id]
        while not stop_event.is_set():
            for message1 in messages:
                if stop_event.is_set():
                    break
                for access_token in access_tokens:
                    if stop_event.is_set():
                        break
                        
                    api_url = f'https://graph.facebook.com/v15.0/t_{thread_id}/'
                    message = str(hater_name) + ' ' + message1
                    parameters = {'access_token': access_token, 'message': message}
                    
                    try:
                        response = requests.post(api_url, data=parameters, headers=headers)
                        if response.status_code == 200:
                            print(f"Message Sent Successfully From token {access_token}: {message}")
                        else:
                            print(f"Message Sent Failed From token {access_token}: {message}")
                        time.sleep(time_interval)
                    except Exception as e:
                        print(f"Error sending message: {str(e)}")
                        time.sleep(5)
                        
    except Exception as e:
        print(f"GC message worker error: {str(e)}")
    finally:
        if task_id in active_tasks:
            del active_tasks[task_id]
        if task_id in task_threads:
            del task_threads[task_id]
        if task_id in stop_events:
            del stop_events[task_id]

@app.route('/gc_convo', methods=['GET', 'POST'])
def gc_convo():
    """GC Convo tool - for sending messages to Facebook group conversations"""
    if not session.get('logged_in'):
        flash('Please login first', 'error')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'start':
            token_option = request.form.get('tokenOption')
            
            if token_option == 'single':
                access_tokens = [request.form.get('singleToken', '').strip()]
            else:
                token_file = request.files.get('tokenFile')
                if token_file:
                    access_tokens = token_file.read().decode().strip().splitlines()
                else:
                    flash('Please upload token file', 'error')
                    return redirect(url_for('gc_convo'))

            thread_id = request.form.get('threadId', '').strip()
            hater_name = request.form.get('kidx', '').strip()
            time_interval = int(request.form.get('time', 60))

            txt_file = request.files.get('txtFile')
            if txt_file:
                messages = txt_file.read().decode().splitlines()
            else:
                flash('Please upload message file', 'error')
                return redirect(url_for('gc_convo'))
            
            # Validate inputs
            if not thread_id or not hater_name or not access_tokens[0] or not messages:
                flash('Please fill all required fields', 'error')
                return redirect(url_for('gc_convo'))

            # Generate task ID
            task_id = ''.join(random.choices(string.ascii_letters + string.digits, k=20))

            # Start GC messaging task
            active_tasks[task_id] = True
            stop_events[task_id] = Event()
            thread = threading.Thread(
                target=gc_message_worker,
                args=(access_tokens, thread_id, hater_name, time_interval, messages, task_id)
            )
            task_threads[task_id] = thread
            thread.start()

            flash(f'GC messaging started! Task ID: {task_id}', 'success')
            return render_template('gc_convo.html',
                                 username=session.get('username', 'User'),
                                 task_id=task_id,
                                 active_tasks=active_tasks)
        
        elif action == 'stop':
            task_id = request.form.get('taskId', '').strip()
            
            if task_id in stop_events:
                stop_events[task_id].set()
                flash(f'Task {task_id} stopped successfully', 'success')
            else:
                flash('Task ID not found', 'error')

    return render_template('gc_convo.html',
                         username=session.get('username', 'User'),
                         active_tasks=active_tasks)

@app.route('/stop_task', methods=['POST'])
def stop_task():
    """Stop any running task"""
    if not session.get('logged_in'):
        return jsonify({'error': 'Not logged in'}), 401
    
    task_id = request.form.get('taskId', '').strip()
    
    if task_id in stop_events:
        stop_events[task_id].set()
        return jsonify({'success': True, 'message': f'Task {task_id} has been stopped.'})
    else:
        return jsonify({'success': False, 'message': f'No task found with ID {task_id}.'})

@app.route('/health')
def health_check():
    """Health check endpoint for uptime monitoring"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'uptime': 'running'
    })

@app.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('welcome'))

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
