import json
import mysql.connector
import math


config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',  
}

conn = mysql.connector.connect(**config)
cursor = conn.cursor()
cursor.execute('CREATE DATABASE IF NOT EXISTS recipes')
conn.commit()
conn.close()

config['database'] = 'recipes'
conn = mysql.connector.connect(**config)
cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS recipes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    cuisine VARCHAR(255),
    title VARCHAR(255),
    rating FLOAT,
    prep_time INT,
    cook_time INT,
    total_time INT,
    description TEXT,
    nutrients JSON,
    serves VARCHAR(255)
)
''')

with open('recipes.json', 'r') as f:
    data = json.load(f)

recipes = list(data.values())

def handle_value(value, default=None):
    if value is None or str(value).lower() == 'nan' or (isinstance(value, float) and math.isnan(value)):
        return default
    return value

# Insert data with enhanced handling and debugging
for i, recipe in enumerate(recipes):
    print(f"Processing recipe {i}: {recipe.get('title', 'Untitled')}")
    
    # Handle all fields
    cuisine = handle_value(recipe.get('cuisine'), 'Unknown Cuisine')
    title = handle_value(recipe.get('title'), 'Untitled')
    rating = handle_value(recipe.get('rating'), None)
    prep_time = handle_value(recipe.get('prep_time'), None)
    cook_time = handle_value(recipe.get('cook_time'), None)
    total_time = handle_value(recipe.get('total_time'), None)
    description = handle_value(recipe.get('description'), '')
    nutrients_raw = recipe.get('nutrients')
    
    if nutrients_raw is None or (isinstance(nutrients_raw, float) and math.isnan(nutrients_raw)):
        nutrients = '{}'
    else:
        nutrients = json.dumps(nutrients_raw)

    serves = handle_value(recipe.get('serves'), 'Unknown Servings')
    
    print(f"  title: {title}, rating: {rating}, prep_time: {prep_time}, cook_time: {cook_time}, total_time: {total_time}, nutrients: {nutrients}")
    
    cursor.execute('''
    INSERT INTO recipes (cuisine, title, rating, prep_time, cook_time, total_time, description, nutrients, serves)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    ''', (
        cuisine,
        title,
        rating,
        prep_time,
        cook_time,
        total_time,
        description,
        nutrients,
        serves
    ))

conn.commit()
conn.close()
print("Database populated successfully.")