from flask import Flask, request, jsonify
import mysql.connector
import json
import re

app = Flask(__name__)

config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',
    'database': 'recipes'
}

def get_db_connection():
    """Establishes a connection to the MySQL database."""
    try:
        conn = mysql.connector.connect(**config)
        return conn
    except mysql.connector.Error as err:
        print(f"Error connecting to database: {err}")
        return None


def parse_filter(value_str):
    """
    Parses a filter string like '<=400' into an operator and a float value.
    Returns a tuple (operator, value).
    """
    if value_str.startswith('>='):
        return '>=', float(value_str[2:])
    elif value_str.startswith('<='):
        return '<=', float(value_str[2:])
    elif value_str.startswith('>'):
        return '>', float(value_str[1:])
    elif value_str.startswith('<'):
        return '<', float(value_str[1:])
    elif value_str.startswith('='):
        return '=', float(value_str[1:])
    else:
        # Default to '=' if no operator is specified
        return '=', float(value_str)

def extract_calories(nutrients_json_str):
    """
    Extracts the numeric calorie value from the 'nutrients' JSON string.
    Returns a float.
    """
    try:
        nutrients = json.loads(nutrients_json_str)
        cal_str = nutrients.get('calories', '0 kcal')
        numeric_part = ''.join(re.findall(r'[\d.]', str(cal_str)))
        return float(numeric_part) if numeric_part else 0.0
    except (json.JSONDecodeError, TypeError):
        return 0.0

def safe_compare(val1, operator, val2):
    """
    Safely compares two values using the given operator string.
    This is a secure alternative to using eval().
    """
    if operator == '>=':
        return val1 >= val2
    if operator == '<=':
        return val1 <= val2
    if operator == '>':
        return val1 > val2
    if operator == '<':
        return val1 < val2
    if operator == '=':
        return val1 == val2
    return False

# --- API Routes ---

@app.route('/', methods=['GET'])
def home():
    """Home route with API usage instructions."""
    return jsonify({'message': 'API is running. Try /api/recipes or /api/recipes/search'})

@app.route('/api/recipes', methods=['GET'])
def get_recipes():
    """
    Fetches a paginated list of all recipes, sorted by rating.
    Query Params:
        - page (int): The page number to retrieve. Default: 1.
        - limit (int): The number of recipes per page. Default: 10.
    """
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 10))
    except ValueError:
        return jsonify({'error': 'Invalid page or limit parameter. Must be an integer.'}), 400

    offset = (page - 1) * limit
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
        
    cursor = conn.cursor(dictionary=True)
    
    # Get the total number of recipes for pagination metadata
    cursor.execute('SELECT COUNT(*) AS count FROM recipes')
    total = cursor.fetchone()['count']
    
    # Fetch the paginated results
    cursor.execute('SELECT * FROM recipes ORDER BY rating DESC LIMIT %s OFFSET %s', (limit, offset))
    rows = cursor.fetchall()
    
    # Process rows to parse the nutrients JSON string into a dictionary
    for row in rows:
        if row.get('nutrients') and isinstance(row['nutrients'], str):
            try:
                row['nutrients'] = json.loads(row['nutrients'])
            except json.JSONDecodeError:
                row['nutrients'] = {} # Default to empty dict if JSON is invalid
    
    conn.close()
    
    return jsonify({
        'page': page,
        'limit': limit,
        'total': total,
        'data': rows
    })

@app.route('/api/recipes/search', methods=['GET'])
def search_recipes():
    """
    Searches for recipes based on various filter criteria.
    Query Params:
        - title (str): Partial match for the recipe title.
        - cuisine (str): Exact match for the cuisine.
        - rating (str): Filter by rating (e.g., '>=4.5', '<4').
        - total_time (str): Filter by total time in minutes (e.g., '<=30').
        - calories (str): Filter by calories (e.g., '<=400').
    """
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500

    cursor = conn.cursor(dictionary=True)
    
    query = 'SELECT * FROM recipes WHERE 1=1'
    params = []
    
    if title := request.args.get('title'):
        query += ' AND title LIKE %s'
        params.append(f'%{title}%')
    
    if cuisine := request.args.get('cuisine'):
        query += ' AND cuisine = %s'
        params.append(cuisine)
    
    if rating_filter := request.args.get('rating'):
        try:
            op, val = parse_filter(rating_filter)
            query += f' AND rating {op} %s'
            params.append(val)
        except ValueError:
            return jsonify({'error': 'Invalid rating filter format.'}), 400
            
    if time_filter := request.args.get('total_time'):
        try:
            op, val = parse_filter(time_filter)
            query += f' AND total_time {op} %s'
            params.append(val)
        except ValueError:
            return jsonify({'error': 'Invalid total_time filter format.'}), 400

    cursor.execute(query, tuple(params))
    rows = cursor.fetchall()
    
    if calories_filter := request.args.get('calories'):
        try:
            op, val = parse_filter(calories_filter)
            rows = [
                row for row in rows 
                if safe_compare(extract_calories(row['nutrients']), op, val)
            ]
        except ValueError:
             return jsonify({'error': 'Invalid calories filter format.'}), 400
    
    for row in rows:
        if row.get('nutrients') and isinstance(row['nutrients'], str):
            try:
                row['nutrients'] = json.loads(row['nutrients'])
            except json.JSONDecodeError:
                row['nutrients'] = {}

    conn.close()
    return jsonify({'data': rows})

if __name__ == '__main__':
    app.run(debug=True)
