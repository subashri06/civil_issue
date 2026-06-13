from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import os
import datetime

app = Flask(__name__)
# Enable CORS so the frontend can easily communicate with the backend
CORS(app)

DB_PATH = os.path.join(os.path.dirname(__file__), 'database.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # This enables column access by name: row['col_name'] 
    return conn

# --- USER ROUTES ---

@app.route('/api/register', methods=['POST'])
def register_user():
    data = request.json
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')

    if not all([name, email, password]):
        return jsonify({"error": "Missing required fields"}), 400

    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO users (name, email, password, date_registered) VALUES (?, ?, ?, ?)",
            (name, email, password, datetime.date.today().isoformat())
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "Email already registered"}), 409
    finally:
        conn.close()

    return jsonify({"message": "User registered successfully", "user": {"name": name, "email": email, "role": "user"}}), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email')
    password = data.get('password')

    if not all([email, password]):
        return jsonify({"error": "Missing email or password"}), 400

    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE email = ? AND password = ?", (email, password)).fetchone()
    conn.close()

    if user:
        return jsonify({
            "message": "Login successful",
            "user": {
                "id": user['id'],
                "name": user['name'],
                "email": user['email'],
                "role": user['role']
            }
        }), 200
    else:
        return jsonify({"error": "Invalid credentials"}), 401

@app.route('/api/users', methods=['GET'])
def get_users():
    conn = get_db_connection()
    users = conn.execute("SELECT id, name, email, role, date_registered FROM users WHERE role = 'user'").fetchall()
    conn.close()
    return jsonify([dict(row) for row in users]), 200


# --- ISSUE ROUTES ---

@app.route('/api/issues', methods=['POST'])
def add_issue():
    data = request.json
    user_name = data.get('name')
    user_email = data.get('email')
    location = data.get('location')
    issue_desc = data.get('issue')
    dept = data.get('dept')
    image_base64 = data.get('image', '')
    date_reported = datetime.date.today().isoformat()

    if not all([user_name, user_email, location, issue_desc, dept]):
        return jsonify({"error": "Missing required fields for issue"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO issues (user_name, user_email, location, issue_desc, dept, image_base64, date_reported)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_name, user_email, location, issue_desc, dept, image_base64, date_reported))
    
    issue_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return jsonify({"message": "Issue reported successfully", "id": issue_id}), 201

@app.route('/api/issues', methods=['GET'])
def get_issues():
    # Optional filters
    email = request.args.get('email')
    dept = request.args.get('dept')

    conn = get_db_connection()
    query = "SELECT * FROM issues ORDER BY id DESC"
    params = []

    if email:
        query = "SELECT * FROM issues WHERE user_email = ? ORDER BY id DESC"
        params = [email]
    elif dept and dept != 'all':
        query = "SELECT * FROM issues WHERE dept = ? ORDER BY id DESC"
        params = [dept]

    issues = conn.execute(query, params).fetchall()
    conn.close()

    # Convert to matching structure with frontend
    result = []
    for row in issues:
        result.append({
            "id": row['id'],
            "name": row['user_name'],
            "email": row['user_email'],
            "location": row['location'],
            "issue": row['issue_desc'],
            "dept": row['dept'],
            "status": row['status'],
            "image": row['image_base64'],
            "date": row['date_reported']
        })

    return jsonify(result), 200

@app.route('/api/issues/<int:issue_id>/status', methods=['PUT'])
def update_issue_status(issue_id):
    data = request.json
    new_status = data.get('status')
    
    if not new_status:
        return jsonify({"error": "Status is required"}), 400
        
    conn = get_db_connection()
    # Check if exists
    issue = conn.execute("SELECT id FROM issues WHERE id = ?", (issue_id,)).fetchone()
    if not issue:
        conn.close()
        return jsonify({"error": "Issue not found"}), 404
        
    conn.execute("UPDATE issues SET status = ? WHERE id = ?", (new_status, issue_id))
    conn.commit()
    conn.close()
    
    return jsonify({"message": "Status updated successfully"}), 200
    
@app.route('/api/issues/<int:issue_id>', methods=['DELETE'])
def delete_issue(issue_id):
    conn = get_db_connection()
    # Check status first (only allow deletion of pending issues)
    issue = conn.execute("SELECT status FROM issues WHERE id = ?", (issue_id,)).fetchone()
    
    if not issue:
        conn.close()
        return jsonify({"error": "Issue not found"}), 404
        
    if issue['status'] != 'pending':
        conn.close()
        return jsonify({"error": "Cannot delete issues that are in-process or solved"}), 400
        
    conn.execute("DELETE FROM issues WHERE id = ?", (issue_id,))
    conn.commit()
    conn.close()
    
    return jsonify({"message": "Issue deleted successfully"}), 200

if __name__ == '__main__':
    # Run the server on port 5000, accessible locally
    app.run(debug=True, port=5000)
