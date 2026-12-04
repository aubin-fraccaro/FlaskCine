from flask import Flask, render_template, request, jsonify
import pymysql
import pymysql.cursors

from config import Config

app = Flask(__name__)
LANGUES = ['français', 'anglais']


def get_db_connection():
    return pymysql.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )


@app.route('/')
def index():
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("SELECT id_seance, horaire, film_id, salle_id, titre, numero, resume FROM seance "
                           "JOIN film ON film.id_film = seance.film_id "
                           "JOIN salle ON salle.id_salle = seance.salle_id "
                           "WHERE horaire > now() ORDER BY horaire ASC LIMIT 1;")
            resultat = cursor.fetchone()
        return jsonify({
            "statut": "succès",
            "message": "Connexion BDD réussie !",
            "donnees": resultat
        }), 200
    except pymysql.MySQLError as error:
        return jsonify({
            "statut": "erreur",
            "message": f"Impossible de se connecter : {str(error)}"
        }), 500
    finally:
        if connection and connection.open:
            connection.close()


@app.route('/admin')
def admin():
    return render_template('admin/index.html')


@app.route('/admin/add_film', methods=['GET', 'POST'])
def add_film():
    if request.method == 'GET':
        return render_template('admin/add_film.html')

    titre = request.form.get('titre', '').strip()
    resume = request.form.get('resume', '').strip()
    affiche = request.form.get('affiche', '').strip()
    langue = request.form.get('langue', '').strip()
    duree_texte = request.form.get('duree', '').strip()
    interdit_16 = 1 if request.form.get('interdit_16') else 0

    try:
        duree = int(duree_texte)
    except ValueError:
        duree = 0

    if (not titre or len(titre) > 255 or not resume or len(resume) >= 600
            or not affiche or langue not in LANGUES
            or not 1 <= duree <= 600):
        return render_template('admin/add_film.html',
                               message='Le formulaire contient des erreurs, merci de vérifier vos information'),500

    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                resultat = cursor.execute('''
                    INSERT INTO film (titre, duree, langue, resume, affiche, interdit_16)
                    VALUES (%s, %s, %s, %s, %s, %s)
                ''', (titre, duree, langue, resume, affiche, interdit_16))
            if resultat != 1:
                return render_template('admin/add_film.html',
                                       message='il y a eu un pb, merci de réesssayer'), 500
            connection.commit()
    except pymysql.MySQLError:
        return render_template('admin/add_film.html',
                               message='il y a eu un pb, merci de réesssayer'), 500

    return render_template('admin/index.html', message=f'le film {titre} a bien été ajouté'), 200


if __name__ == '__main__':
    app.run()
