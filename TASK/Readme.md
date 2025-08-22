python3 -m venv venv


source venv/bin/activate


pip install flask streamlit pandas mysql-connector-python


python db_setup.py


python app.py


streamlit run frontend.py


curl "http://localhost:5000/api/recipes?page=1&limit=5"


curl "http://localhost:5000/api/recipes/search?title=Melomakarona&cuisine=Greek&calories=<=200"