from flask import Flask, render_template, request, redirect, url_for, jsonify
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
    connection = get_db_connection()
    with connection.cursor() as cursor:
        sql = ("SELECT DATE_FORMAT(horaire, '%d/%m/%Y à %Hh%i') AS date_formatee, "
               "titre, nom, numero, affiche, resume, interdit_16 FROM `seance` "
               "JOIN film ON film.id_film= seance.film_id "
               "JOIN salle ON salle.id_salle = seance.salle_id "
               "WHERE horaire > now() order by horaire ASC "
               "LIMIT 0,3;")
        print(sql)
        cursor.execute(sql)
        seances = cursor.fetchall()
        print(seances)
    connection.close()
    return render_template('index.html', seances=seances)


@app.route('/seances')
def seances():
    connection = get_db_connection()
    with connection.cursor() as cursor:
        # format français pour obtenir les noms des jours en français
        cursor.execute("SET lc_time_names = 'fr_FR'")

        sql_s1 = ("SELECT DATE_FORMAT(horaire, '%W %e %M à %Hh%i') AS date_formatee, "
                  "titre, nom, numero, affiche, resume, version  FROM `seance` "
                  "JOIN film ON film.id_film= seance.film_id "
                  "JOIN salle ON salle.id_salle = seance.salle_id "
                  "WHERE numero = 1 AND horaire > now() AND horaire < now() + INTERVAL 14 DAY "
                  "ORDER BY horaire ASC; ")
        cursor.execute(sql_s1)
        seances_s1 = cursor.fetchall()

        sql_s2 = ("SELECT DATE_FORMAT(horaire, '%W %e %M à %Hh%i') AS date_formatee, "
                  "titre, nom, numero, affiche, resume, version  FROM `seance` "
                  "JOIN film ON film.id_film= seance.film_id "
                  "JOIN salle ON salle.id_salle = seance.salle_id "
                  "WHERE numero = 2 AND horaire > now() AND horaire < now() + INTERVAL 14 DAY "
                  "ORDER BY horaire ASC; ")
        cursor.execute(sql_s2)
        seances_s2 = cursor.fetchall()

        sql_s3 = ("SELECT DATE_FORMAT(horaire, '%W %e %M à %Hh%i') AS date_formatee, "
                  "titre, nom, numero, affiche, resume, version  FROM `seance` "
                  "JOIN film ON film.id_film= seance.film_id "
                  "JOIN salle ON salle.id_salle = seance.salle_id "
                  "WHERE numero = 3 AND horaire > now() AND horaire < now() + INTERVAL 14 DAY "
                  "ORDER BY horaire ASC; ")
        cursor.execute(sql_s3)
        seances_s3 = cursor.fetchall()
    connection.close()
    return render_template('seances.html', s1=seances_s1, s2=seances_s2, s3=seances_s3)


def get_seances_salle(numSalle):
    connection = get_db_connection()
    with connection.cursor() as cursor:
        # séances du jour pour le numéro de salle (et pas l'id de la salle)
        cursor.execute("SELECT DATE_FORMAT(horaire, '%%Hh%%i') AS horaire, titre, "
                       "IF(version = 'VF', 'F', 'O') AS version, "
                       "IF(interdit_16 = 1, '16', '') AS interdiction FROM seance "
                       "JOIN film ON film.id_film = seance.film_id "
                       "JOIN salle ON salle.id_salle = seance.salle_id "
                       "WHERE numero = %s AND DATE(horaire) = CURRENT_DATE() "
                       "ORDER BY seance.horaire ASC", (numSalle,))
        seances = cursor.fetchall()
        print(seances)
    connection.close()
    return seances


@app.route('/seances/<int:numSalle>')
def seances_salle(numSalle):
    seances = get_seances_salle(numSalle)
    return render_template('seances_salle.html', numSalle=numSalle, seances=seances)


@app.route('/getseances/<int:numSalle>')
def getseances(numSalle):
    seances = get_seances_salle(numSalle)
    return jsonify(seances)


@app.route('/film/')
def film_sans_variable():
    return redirect(url_for('index'))


@app.route('/film/<int:id_film>')
def film(id_film):
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT titre, duree, interdit_16, affiche, resume FROM film WHERE id_film = %s", (id_film,))
        film = cursor.fetchone()

        # séances du film (les % de DATE_FORMAT sont doublés à cause du paramètre %s)
        cursor.execute("SET lc_time_names = 'fr_FR'")
        cursor.execute("SELECT DATE_FORMAT(horaire, '%%W %%e %%M à %%Hh%%i') AS date_formatee, numero, version "
                       "FROM seance JOIN salle ON salle.id_salle = seance.salle_id "
                       "WHERE film_id = %s AND horaire > now() ORDER BY horaire ASC", (id_film,))
        seances = cursor.fetchall()
    connection.close()
    return render_template('film.html', film=film, seances=seances)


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
    print(titre, duree_texte, langue, resume, affiche, interdit_16)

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
