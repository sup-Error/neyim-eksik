from flask import Flask, render_template, request
import requests
from deep_translator import GoogleTranslator

app = Flask(__name__)

tr_to_en = GoogleTranslator(source='tr', target='en')
en_to_tr = GoogleTranslator(source='en', target='tr')

COMMON_INGREDIENTS = ["tavuk", "patates", "yumurta", "domates", "biber", "soğan", "süt", "un", "peynir", "kıyma", "makarna", "pirinç"]

@app.route('/', methods=['GET', 'POST'])
def index():
    recipes = []
    search_term = ""
    error = None

    if request.method == 'POST':
        # BUG FIX: form field was 'ingredient' in HTML but backend read 'ingredients_list'
        # Now we read 'ingredient' directly (single input field approach)
        search_term = request.form.get('ingredient', '').strip()

        if search_term:
            try:
                # Translate each ingredient separately for better accuracy
                # e.g. "tavuk, patates" -> ["chicken", "potato"]
                raw_parts = [p.strip() for p in search_term.replace(';', ',').split(',') if p.strip()]
                
                en_parts = []
                for part in raw_parts[:3]:  # TheMealDB free API supports up to 3 ingredients
                    try:
                        translated = tr_to_en.translate(part)
                        en_parts.append(translated.strip().replace(' ', '_'))
                    except:
                        en_parts.append(part.strip().replace(' ', '_'))

                query = ','.join(en_parts)
                url = f"https://www.themealdb.com/api/json/v1/1/filter.php?i={query}"
                response = requests.get(url, timeout=10)
                data = response.json()

                if data and data.get('meals'):
                    for meal in data['meals']:
                        try:
                            meal['tr_name'] = en_to_tr.translate(meal['strMeal'])
                        except:
                            meal['tr_name'] = meal['strMeal']
                        recipes.append(meal)
                # If no results with multiple ingredients, try just the first one
                elif len(en_parts) > 1:
                    url2 = f"https://www.themealdb.com/api/json/v1/1/filter.php?i={en_parts[0]}"
                    response2 = requests.get(url2, timeout=10)
                    data2 = response2.json()
                    if data2 and data2.get('meals'):
                        for meal in data2['meals'][:12]:
                            try:
                                meal['tr_name'] = en_to_tr.translate(meal['strMeal'])
                            except:
                                meal['tr_name'] = meal['strMeal']
                            recipes.append(meal)

            except Exception as e:
                print(f"Hata oluştu: {e}")
                error = "Bir hata oluştu. Lütfen tekrar deneyin."

    return render_template('index.html', recipes=recipes, suggestions=COMMON_INGREDIENTS, search_term=search_term, error=error)


@app.route('/recipe/<id>')
def recipe_detail(id):
    try:
        url = f"https://www.themealdb.com/api/json/v1/1/lookup.php?i={id}"
        resp = requests.get(url, timeout=10)
        meal = resp.json()['meals'][0]

        # BUG FIX: was passing 'title' but detail.html used 'title_tr'
        # Now we pass 'title_tr' consistently
        title_tr = en_to_tr.translate(meal['strMeal'])

        try:
            instructions_tr = en_to_tr.translate(meal['strInstructions'])
        except:
            instructions_tr = meal['strInstructions']

        # BUG FIX: ingredients were built but never passed to template
        ingredients = []
        for i in range(1, 21):
            ing = meal.get(f'strIngredient{i}')
            meas = meal.get(f'strMeasure{i}')
            if ing and ing.strip():
                try:
                    ing_tr = en_to_tr.translate(ing)
                except:
                    ing_tr = ing
                try:
                    meas_tr = en_to_tr.translate(meas) if meas and meas.strip() else ""
                except:
                    meas_tr = meas or ""
                ingredients.append({'amount': meas_tr.strip(), 'name': ing_tr.strip()})

        category_tr = ""
        if meal.get('strCategory'):
            try:
                category_tr = en_to_tr.translate(meal['strCategory'])
            except:
                category_tr = meal['strCategory']

        return render_template('detail.html',
                               meal=meal,
                               title_tr=title_tr,
                               instructions=instructions_tr,
                               ingredients=ingredients,
                               category_tr=category_tr)
    except Exception as e:
        print(f"Detay hatası: {e}")
        return render_template('error.html', message="Tarif detayları alınamadı.")


if __name__ == '__main__':
    app.run(debug=True)
