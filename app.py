from flask import Flask, render_template, request, redirect, session, url_for, send_file
import joblib
import io
import pandas as pd
from sklearn.preprocessing import LabelEncoder

app = Flask(__name__)
app.secret_key = 'abcd_4321' 

# Load trained model
try:
    model = joblib.load("model_pipeline_gnb.pkl")
    encoder_jurusan = joblib.load("label_encoder_jurusan.pkl")
except Exception as e:
    print(f"Gagal memuat model atau encoder: {e}")
    raise e

encoder_kelompok = LabelEncoder()
encoder_kelompok.fit(['Humaniora', 'Ilmu Sosial', 'Ilmu Alam & Formal', 'Terapan'])

kolom_input = [
    "Matematika", "Seni Budaya", "Bahasa Indonesia", "Bahasa Inggris",
    "Fisika", "Kimia", "Biologi", "Matematika Lanjut",
    "Sosiologi", "Ekonomi", "Geografi", "Sejarah",
    "R", "I", "A", "S", "E", "C",
    "Rumpun Ilmu"
]

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/form', methods=['GET', 'POST'])
def form():
    if request.method == 'POST':
        session['nama'] = request.form.get('nama')
        session['Matematika'] = request.form.get('Matematika')
        session['Seni_Budaya'] = request.form.get('Seni_Budaya')
        session['Bahasa_Indonesia'] = request.form.get('Bahasa_Indonesia')
        session['Bahasa_Inggris'] = request.form.get('Bahasa_Inggris')
        session['Fisika'] = request.form.get('Fisika')
        session['Kimia'] = request.form.get('Kimia')
        session['Biologi'] = request.form.get('Biologi')
        session['Matematika_Lanjut'] = request.form.get('Matematika_Lanjut')
        session['Sosiologi'] = request.form.get('Sosiologi')
        session['Ekonomi'] = request.form.get('Ekonomi')
        session['Geografi'] = request.form.get('Geografi')
        session['Sejarah'] = request.form.get('Sejarah')
        return redirect(url_for('form2'))
    return render_template('form_test.html')

@app.route('/form2', methods=['GET', 'POST'])
def form2():
    if request.method == 'POST':
        riasec_kode = ['R', 'I', 'A', 'S', 'E', 'C']
        for kode in riasec_kode:
            session[kode] = len(request.form.getlist(kode))

        return redirect(url_for('output'))

    return render_template('form_kepribadian.html')

@app.route('/proses', methods=['GET', 'POST'])
def output():
    prediction = None
    all_probabilities = {}

    try:
        nilai_data = [
            max(60, int(float(session.get('Matematika', '0').replace(',', '.')))),
            max(60, int(float(session.get('Seni_Budaya', '0').replace(',', '.')))),
            max(60, int(float(session.get('Bahasa_Indonesia', '0').replace(',', '.')))),
            max(60, int(float(session.get('Bahasa_Inggris', '0').replace(',', '.')))),
            max(60, int(float(session.get('Fisika', '0').replace(',', '.')))),
            max(60, int(float(session.get('Kimia', '0').replace(',', '.')))),
            max(60, int(float(session.get('Biologi', '0').replace(',', '.')))),
            max(60, int(float(session.get('Matematika_Lanjut', '0').replace(',', '.')))),
            max(60, int(float(session.get('Sosiologi', '0').replace(',', '.')))),
            max(60, int(float(session.get('Ekonomi', '0').replace(',', '.')))),
            max(60, int(float(session.get('Geografi', '0').replace(',', '.')))),
            max(60, int(float(session.get('Sejarah', '0').replace(',', '.')))),
            int(session.get('R', 0)),
            int(session.get('I', 0)),
            int(session.get('A', 0)),
            int(session.get('S', 0)),
            int(session.get('E', 0)),
            int(session.get('C', 0))
        ]

        kelompok_list = ['Humaniora', 'Ilmu Sosial', 'Ilmu Alam & Formal', 'Terapan']

        for kelompok in kelompok_list:
            data_kombinasi = nilai_data + [kelompok]
            input_df = pd.DataFrame([data_kombinasi], columns=kolom_input)

            proba_values = model.predict_proba(input_df)[0]
            proba_labels = model.classes_

            probabilities = {}
            fakultas_kosong = 0.0

            for label_enc, prob in zip(proba_labels, proba_values):
                label = encoder_jurusan.inverse_transform([label_enc])[0]
                if "Kosong" in label:
                    fakultas_kosong += prob * 100
                else:
                    base_label = label.split(" (")[0]
                    if base_label in probabilities:
                        probabilities[base_label] += round(prob * 100, 2)
                    else:
                        probabilities[base_label] = round(prob * 100, 2)

            if fakultas_kosong > 0:
                probabilities["Tidak Ada"] = round(fakultas_kosong, 2)

            all_probabilities[kelompok] = probabilities

        session['hasil_prediksi'] = all_probabilities

        print("All Probabilities:", all_probabilities)

    except Exception as e:
        prediction = f"Terjadi kesalahan: {str(e)}"
        print("❌ ERROR:", e)

    return render_template('output.html', prediction=prediction, all_probabilities=all_probabilities)

@app.route('/download')
def download_excel():
    from flask import send_file
    import io

    nama = session.get('nama', 'User')

    mapel_keys = [
        'Matematika', 'Seni_Budaya', 'Bahasa_Indonesia', 'Bahasa_Inggris',
        'Fisika', 'Kimia', 'Biologi', 'Matematika_Lanjut',
        'Sosiologi', 'Ekonomi', 'Geografi', 'Sejarah'
    ]
    riasec_keys = ['R', 'I', 'A', 'S', 'E', 'C']

    nilai_mapel = {k.replace('_', ' '): session.get(k, '') for k in mapel_keys}
    nilai_riasec = {f"RIASEC - {k}": session.get(k, '') for k in riasec_keys}

    input_dict = {
        "Nama": nama,
        **nilai_mapel,
        **nilai_riasec
    }

    prediksi = session.get('hasil_prediksi', {})
    rekomendasi_rows = []

    for rumpun, jurusan_dict in prediksi.items():
        for jurusan, persen in jurusan_dict.items():
            if persen > 0:
                rekomendasi_rows.append({
                    'Rumpun Ilmu': rumpun,
                    'Jurusan': jurusan,
                    'Persentase (%)': persen
                })

    df_input = pd.DataFrame([input_dict])
    df_rekomendasi = pd.DataFrame(rekomendasi_rows)

    df_combined = pd.concat([
        df_input,
        pd.DataFrame([{}]),  # baris kosong
        df_rekomendasi
    ], ignore_index=True)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df_combined.to_excel(writer, index=False, sheet_name='Input & Rekomendasi')

    output.seek(0)
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'hasil_{nama}.xlsx'
    )

if __name__ == '__main__':
    app.run(debug=True)