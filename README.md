# Smart Service System – SLA Aging & Search Resource Monitor

## Fitur
1. Monitoring SLA: membaca kolom `SLA 7 Days`, `SLA 9 Days`, `SLA 16 Days (BA)`, dan `SLA 30 Days (BA)` dari spreadsheet.
2. Peringatan: menandai baris dengan status `Overdue`, menampilkan toast/peringatan di dashboard, filter per jenis SLA, dan unduh daftar alert.
3. Aging: menampilkan ringkasan kolom `Aging WO KPI (berjalan)`, `Aging SLA (Tidak melihat hold)`, dan `Aging ATP`.
4. Search Engine: pencarian seluruh kolom atau kolom pilihan, waktu pencarian dan hasil.
5. Resource monitor: snapshot penggunaan RAM dan CPU sebelum/sesudah pencarian menggunakan `psutil`, grafik, dan unduh log.
6. Data Explorer dan ekspor Excel.

## Ketentuan SLA yang digunakan
Aplikasi tidak membuat ambang SLA baru. Indikator SLA dibaca dari kolom status yang sudah ada pada dataset: `SLA 7 Days`, `SLA 9 Days`, `SLA 16 Days (BA)`, dan `SLA 30 Days (BA)`. Nilai yang dikenali sebagai pelanggaran adalah `Overdue`, `Over due`, `Late`, atau `Breach` (tidak peka huruf besar/kecil). Data aktif secara default mengecualikan `Status SF = Completed` dan `Opportunity: Stage = Cancellation`; opsi untuk menyertakannya tersedia di halaman Monitoring SLA. Baris On Hold tetap terlihat karena dataset tidak menyediakan aturan pengecualian SLA hold yang dapat dipastikan dari data status saja.

## Menjalankan di Windows
1. Ekstrak ZIP.
2. Buka CMD di folder hasil ekstrak.
3. Jalankan:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   python -m streamlit run app.py
   ```
4. Buka `http://localhost:8501`.

## Catatan
- Notifikasi muncul di dashboard saat aplikasi dibuka/diperbarui dan saat jumlah alert berubah. Ini bukan notifikasi email/SMS/push ketika aplikasi tertutup.
- Penggunaan CPU/RAM adalah snapshot penggunaan seluruh komputer ketika pencarian dilakukan, bukan penggunaan eksklusif proses aplikasi.
- Riwayat dan pengukuran disimpan di session Streamlit, sehingga hilang ketika sesi berakhir.
