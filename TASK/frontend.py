import streamlit as st
import requests
import pandas as pd
import math

API_BASE = 'http://localhost:5000'

def get_stars(rating):
    if rating is None or math.isnan(rating):
        return 'N/A'
    full = int(rating)
    half = '½' if rating - full >= 0.5 else ''
    return '★' * full + half + '☆' * (5 - full - (1 if half else 0))

def fetch_recipes(page, limit):
    response = requests.get(f'{API_BASE}/api/recipes?page={page}&limit={limit}')
    if response.status_code == 200:
        return response.json()
    return {'data': [], 'total': 0}

def search_recipes(filters):
    params = '&'.join([f'{k}={v}' for k, v in filters.items() if v])
    response = requests.get(f'{API_BASE}/api/recipes/search?{params}')
    if response.status_code == 200:
        return response.json()['data']
    return []

st.title('Recipe Browser')

per_page = st.selectbox('Results per page', [15, 20, 25, 30, 35, 40, 45, 50], index=0)

col1, col2, col3, col4 = st.columns(4)
title_filter = col1.text_input('Title contains')
cuisine_filter = col2.text_input('Cuisine')
rating_filter = col3.text_input('Rating (e.g., >=4.5)')
total_time_filter = col4.text_input('Total Time (e.g., <=120)')

calories_filter = st.text_input('Calories (e.g., <=400)')

filters = {
    'title': title_filter,
    'cuisine': cuisine_filter,
    'rating': rating_filter,
    'total_time': total_time_filter,
    'calories': calories_filter
}

if any(filters.values()):
    recipes = search_recipes(filters)
    total = len(recipes)
    page = 1  
    if not recipes:
        st.warning('No results found.')
else:
    page = st.number_input('Page', min_value=1, value=1)
    data = fetch_recipes(page, per_page)
    recipes = data['data']
    total = data['total']
    if total == 0:
        st.warning('No data available.')

if recipes:
    df = pd.DataFrame(recipes)
    df['title'] = df['title'].fillna('Untitled')
    df['title'] = df['title'].apply(lambda x: (x[:50] + '...') if isinstance(x, str) and len(x) > 50 else x)
    df['rating'] = df['rating'].apply(get_stars)
    df['total_time'] = df['total_time'].apply(lambda x: f'{x} min' if x is not None and not math.isnan(x) else 'N/A')
    df['serves'] = df['serves'].apply(lambda x: x if x else 'N/A')
    
    display_df = df[['title', 'cuisine', 'rating', 'total_time', 'serves']]
    
    selected = st.dataframe(display_df, use_container_width=True, hide_index=False, on_select='rerun', selection_mode='single-row')
    
    if selected['selection']['rows']:
        row_idx = selected['selection']['rows'][0]
        recipe = recipes[row_idx]
        nutrients = recipe['nutrients'] or {}  
        
        with st.sidebar:
            st.header(f"{recipe['title']} ({recipe['cuisine']})")
            
            st.subheader('Description')
            st.write(recipe['description'] if recipe['description'] else 'No description available')
            
            # Total Time with expander
            total_time = recipe.get('total_time', 'N/A')
            with st.expander(f"Total Time: {total_time} min" if total_time != 'N/A' else "Total Time: N/A"):
                st.write(f"Prep Time: {recipe.get('prep_time', 'N/A')} min")
                st.write(f"Cook Time: {recipe.get('cook_time', 'N/A')} min")
            
            st.subheader('Ingredients')
            st.write(recipe.get('ingredients', ['Not available']))
            
            st.subheader('Instructions')
            st.write(recipe.get('instructions', ['Not available']))
            
            st.subheader('Nutrition')
            nut_df = pd.DataFrame({
                'Nutrient': ['Calories', 'Carbohydrates', 'Cholesterol', 'Fiber', 'Protein', 
                            'Saturated Fat', 'Sodium', 'Sugar', 'Fat', 'Unsaturated Fat'],
                'Value': [
                    nutrients.get('calories', 'N/A'),
                    nutrients.get('carbohydrateContent', 'N/A'),
                    nutrients.get('cholesterolContent', 'N/A'),
                    nutrients.get('fiberContent', 'N/A'),
                    nutrients.get('proteinContent', 'N/A'),
                    nutrients.get('saturatedFatContent', 'N/A'),
                    nutrients.get('sodiumContent', 'N/A'),
                    nutrients.get('sugarContent', 'N/A'),
                    nutrients.get('fatContent', 'N/A'),
                    nutrients.get('unsaturatedFatContent', 'N/A')
                ]
            })
            st.table(nut_df)
else:
    st.info('Apply filters or navigate pages to see recipes.')

if not any(filters.values()):
    st.write(f"Showing page {page} of {math.ceil(total / per_page)}")