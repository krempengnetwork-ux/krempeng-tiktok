# krempeng-tiktok

Konektor TikTok untuk channel Perjalanan Krempeng. Terpisah dari konektor YouTube: repository `krempeng-video` cuma dibaca, tidak pernah diubah.

Semua video masuk sebagai **privat ("Hanya saya")** dengan label AI. Menjadikannya publik dilakukan sendiri di aplikasi TikTok.

## 1. Aplikasi TikTok
1. Buka https://developers.tiktok.com, login, lalu buat aplikasi di **Manage apps**.
2. Pindah ke **Sandbox**, buat sandbox baru.
3. Tambahkan **Login Kit** (Web) dan **Content Posting API**, lalu nyalakan **Direct Post**. Izin yang dipakai: `user.info.basic` dan `video.publish`.
4. Redirect URI di Login Kit: `https://github.com/krempengnetwork-ux/krempeng-tiktok`
5. Di **Sandbox settings > Target users**, tambahkan akun TikTok channel. Tekan **Apply changes**.

## 2. Kunci di GitHub
Di repository ini: **Settings > Secrets and variables > Actions**.

Tab **Variables**:
| Nama | Isi |
|---|---|
| `TT_CLIENT_KEY` | Client key dari sandbox |
| `TT_REDIRECT_URI` | sama persis dengan Redirect URI di atas |
| `TT_USERNAME` | username TikTok channel |

Tab **Secrets**:
| Nama | Isi |
|---|---|
| `TT_CLIENT_SECRET` | Client secret dari sandbox |
| `GH_PAT` | fine-grained token GitHub, hanya untuk repository ini, izin **Secrets: Read and write** |

`GH_PAT` diperlukan karena TikTok mengganti kunci login setiap kali dipakai, jadi konektor harus menyimpan yang baru. Kalau token ini kedaluwarsa, konektor berhenti sampai diganti.

## 3. Login (sekali saja)
1. **Actions > Upload ke TikTok > Run workflow**, pilih `link`. Buka link yang muncul di log, login ke akun channel, izinkan.
2. Browser pindah ke halaman GitHub. Salin **seluruh alamat** di browser (ada `code=` di dalamnya), simpan sebagai Secret `TT_CODE`.
3. Langsung jalankan `masuk`, karena kodenya cepat kedaluwarsa. Setelah berhasil, hapus `TT_CODE`.

## 4. Pakai
1. Ubah akun TikTok ke **Akun Privat**. TikTok menolak kiriman kalau akun masih publik.
2. Jalankan `cek`, lalu `upload` dengan jumlah `1`. Lihat hasilnya di TikTok.
3. Kalau sudah benar, `upload` sampai 15 per jalan.
4. Ubah akun kembali ke publik, lalu ubah setiap video ke **Semua orang**.

Kirim otomatis tiap hari jam 10.23 WIB: tambahkan Variable `TT_OTOMATIS` berisi `ya`. Cuma berhasil saat akun sedang privat.

## Catatan kiriman
`tiktok.json` mencatat video yang sudah dikirim supaya tidak dobel. Status `diproses` berarti hasilnya belum pasti: cek TikTok dulu. Untuk mengirim ulang satu video, hapus entrinya.
