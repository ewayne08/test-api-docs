from flask import Flask, request, jsonify
from datetime import datetime
import sqlite3

app = Flask(__name__)

class UserDatabase:
    """Database handler for user operations"""
    
    def __init__(self, db_path='users.db'):
        """
        Initialize the user database
        
        Args:
            db_path (str): Path to the SQLite database file
        """
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """Create users table if it doesn't exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
    
    def get_all_users(self):
        """
        Retrieve all users from database
        
        Returns:
            list: List of user dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, name, email, created_at FROM users')
        users = [
            {'id': row[0], 'name': row[1], 'email': row[2], 'created_at': row[3]}
            for row in cursor.fetchall()
        ]
        conn.close()
        return users
    
    def create_user(self, name, email):
        """
        Create a new user
        
        Args:
            name (str): User's full name
            email (str): User's email address
            
        Returns:
            dict: Created user object with id
            
        Raises:
            ValueError: If email already exists
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT INTO users (name, email) VALUES (?, ?)',
                (name, email)
            )
            conn.commit()
            user_id = cursor.lastrowid
            conn.close()
            return {'id': user_id, 'name': name, 'email': email}
        except sqlite3.IntegrityError:
            conn.close()
            raise ValueError(f"User with email {email} already exists")

db = UserDatabase()

@app.route('/api/users', methods=['GET'])
def get_users():
    """
    Get all users
    
    Returns:
        JSON: List of all users
        
    Example:
        GET /api/users
        Response: [{"id": 1, "name": "John Doe", "email": "john@example.com"}]
    """
    users = db.get_all_users()
    return jsonify({'users': users, 'count': len(users)}), 200

@app.route('/api/users', methods=['POST'])
def create_user():
    """
    Create a new user
    
    Request Body:
        name (str): User's full name
        email (str): User's email address
        
    Returns:
        JSON: Created user object
        
    Example:
        POST /api/users
        Body: {"name": "John Doe", "email": "john@example.com"}
        Response: {"user": {"id": 1, "name": "John Doe", "email": "john@example.com"}}
    """
    data = request.get_json()
    
    if not data or 'name' not in data or 'email' not in data:
        return jsonify({'error': 'Name and email are required'}), 400
    
    try:
        user = db.create_user(data['name'], data['email'])
        return jsonify({'user': user, 'message': 'User created successfully'}), 201
    except ValueError as e:
        return jsonify({'error': str(e)}), 409

@app.route('/api/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    """
    Get a specific user by ID
    
    Args:
        user_id (int): The user's unique identifier
        
    Returns:
        JSON: User object if found, error message if not
        
    Example:
        GET /api/users/1
        Response: {"user": {"id": 1, "name": "John Doe", "email": "john@example.com"}}
    """
    users = db.get_all_users()
    user = next((u for u in users if u['id'] == user_id), None)
    
    if user:
        return jsonify({'user': user}), 200
    else:
        return jsonify({'error': 'User not found'}), 404

@app.route('/api/health', methods=['GET'])
def health_check():
    """
    Health check endpoint
    
    Returns:
        JSON: Server status and timestamp
        
    Example:
        GET /api/health
        Response: {"status": "healthy", "timestamp": "2025-10-27T18:30:00"}
    """
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    }), 200

def validate_email(email):
    """
    Validate email format
    
    Args:
        email (str): Email address to validate
        
    Returns:
        bool: True if valid email format, False otherwise
        
    Example:
        >>> validate_email("test@example.com")
        True
        >>> validate_email("invalid-email")
        False
    """
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

if __name__ == '__main__':
    app.run(debug=True, port=5000)
