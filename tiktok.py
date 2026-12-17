"""Konektor TikTok buatan sendiri untuk Perjalanan Krempeng. Tanpa pustaka tambahan.
  python3 tiktok.py link        cetak link izin TikTok
  python3 tiktok.py masuk       tukar TT_CODE jadi kunci login, lalu simpan ke Secrets
  python3 tiktok.py cek         cek login dan daftar video yang belum dikirim
  python3 tiktok.py upload N    kirim N video berikutnya sebagai privat ("Hanya saya")
Video dan judul cuma DIBACA dari repository krempeng-video. Tidak ada yang diubah di sana.
Kunci tidak pernah dicetak atau disimpan di file.
"""
import json, os, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

API = os.environ.get("TT_API_URL", "https://open.tiktokapis.com")
JADWAL = os.environ.get("TT_JADWAL_URL",
                        "https://raw.githubusercontent.com/krempengnetwork-ux/krempeng-video/main/jadwal.json")
CATATAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tiktok.json")
JEDA = float(os.environ.get("TT_JEDA", "12"))  # TikTok: paling banyak 6 permintaan upload per menit
PAKET = 15
PESAN = {
    "unaudited_client_can_only_post_to_private_accounts":
        "akun TikTok masih publik. Ubah dulu ke Akun Privat di aplikasi TikTok, lalu jalankan lagi.",
    "spam_risk_too_many_posts": "batas harian TikTok sudah penuh. Lanjutkan besok.",
    "reached_active_user_cap": "batas harian aplikasi TikTok sudah penuh. Lanjutkan besok.",
    "spam_risk_user_banned_from_posting": "TikTok sedang melarang akun ini memposting. Cek aplikasi TikTok.",
    "scope_not_authorized": "izin video.publish belum diberikan. Ulangi langkah link dan masuk.",
    "access_token_invalid": "login TikTok tidak berlaku. Ulangi langkah link dan masuk.",
}


class Gagal(Exception):
    pass


def env(nama):
    v = os.environ.get(nama, "").strip()
    if not v:
        raise Gagal(f"{nama} belum diisi")
    return v


def buka(url, data=None, headers=None, method=None, coba=1):
    """Kirim permintaan. Pesan error tidak memuat alamat, karena alamat upload berisi kunci."""
    for n in range(1, coba + 1):
        try:
            r = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
            with urllib.request.urlopen(r, timeout=300) as x:
                return x.status, x.read()
        except urllib.error.HTTPError as e:
            if e.code >= 500 and n < coba:
                time.sleep(3 * n)
                continue
            return e.code, e.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if n < coba:
                time.sleep(3 * n)
                continue
            raise Gagal(f"koneksi gagal: {getattr(e, 'reason', e)}")


def isi_json(status, b):
    try:
        j = json.loads(b)
        if isinstance(j, dict):
            return j
    except ValueError:
        pass
    raise Gagal(f"jawaban TikTok tidak dikenali (HTTP {status})")


def api(token, jalur, data=None, coba=1):
    j = isi_json(*buka(f"{API}/v2/{jalur}", json.dumps(data or {}).encode(),
                       {"Authorization": "Bearer " + token, "Content-Type": "application/json; charset=UTF-8"},
                       "POST", coba))
    e = j.get("error") or {}
    if e.get("code") != "ok":
        raise Gagal(PESAN.get(e.get("code")) or f"TikTok menolak: {e.get('code')} {e.get('message', '')}")
    return j.get("data") or {}


def simpan_kunci(nilai):
    """Simpan kunci login ke Secrets repository ini lewat gh. Nilainya lewat stdin, bukan argumen."""
    env("GH_TOKEN")
    r = subprocess.run(["gh", "secret", "set", "TT_REFRESH_TOKEN", "--repo", env("GITHUB_REPOSITORY")],
                       input=nilai, text=True, capture_output=True)
    if r.returncode:
        raise Gagal("tidak bisa menyimpan kunci ke Secrets. Cek GH_PAT: harus punya izin Secrets Read and write "
                    "untuk repository ini dan belum kedaluwarsa.")


def samarkan(*nilai):
    if os.environ.get("GITHUB_ACTIONS"):
        for v in nilai:
            print(f"::add-mask::{v}", flush=True)


def minta_token(**isi):
    data = {"client_key": env("TT_CLIENT_KEY"), "client_secret": env("TT_CLIENT_SECRET"), **isi}
    j = isi_json(*buka(f"{API}/v2/oauth/token/", urllib.parse.urlencode(data).encode(),
                       {"Content-Type": "application/x-www-form-urlencoded"}, "POST"))
    if not j.get("access_token") or not j.get("refresh_token"):
        raise Gagal(f"login ditolak TikTok: {j.get('error')} {j.get('error_description', '')}")
    samarkan(j["access_token"], j["refresh_token"])
    # TikTok mengganti refresh token setiap dipakai, jadi yang baru harus disimpan sebelum hal lain.
    simpan_kunci(j["refresh_token"])
    return j["access_token"]


def login():
    lama = env("TT_REFRESH_TOKEN")
    simpan_kunci(lama)  # pastikan bisa menyimpan SEBELUM kunci lama hangus
    return minta_token(grant_type="refresh_token", refresh_token=lama)


def info_akun(token):
    c = api(token, "post/publish/creator_info/query/", coba=3)
    nama = c.get("creator_username", "")
    if nama.lower() != env("TT_USERNAME").lstrip("@").lower():
        raise Gagal(f"login masuk ke akun @{nama}, bukan akun di TT_USERNAME")
    if "SELF_ONLY" not in (c.get("privacy_level_options") or []):
        raise Gagal("akun ini tidak menyediakan pilihan privat")
    return c


def baca_catatan():
    if not os.path.exists(CATATAN):
        return {}
    with open(CATATAN) as f:
        return json.load(f)


def simpan_catatan(c):
    with open(CATATAN + ".tmp", "w") as f:
        json.dump(c, f, ensure_ascii=False, indent=2)
    os.replace(CATATAN + ".tmp", CATATAN)


def ambil(url):
    s, b = buka(url, coba=3)
    if s != 200:
        raise Gagal(f"file {url.split('/')[-1]} tidak bisa dibuka (HTTP {s})")
    return b


def nomor(v):
    return v["video"].split("/")[-1]


def status(token, pid):
    """Tunggu hasil. None kalau TikTok masih memproses."""
    for _ in range(24):
        s = api(token, "post/publish/status/fetch/", {"publish_id": pid}, coba=3)
        if s.get("status") in ("PUBLISH_COMPLETE", "FAILED"):
            return s
        time.sleep(JEDA / 2)
    return None


def catat_hasil(token, catatan, n):
    s = status(token, catatan[n]["publish_id"])
    if s:
        catatan[n]["status"] = "terkirim" if s["status"] == "PUBLISH_COMPLETE" else "gagal"
        if s["status"] == "FAILED":
            catatan[n]["alasan"] = s.get("fail_reason", "tidak disebutkan")
        simpan_catatan(catatan)
    return catatan[n]["status"]


def kirim(token, catatan, v):
    n, isi = nomor(v), ambil(v["video"])
    if isi[4:8] != b"ftyp" or len(isi) > 64_000_000:
        raise Gagal(f"{n} bukan MP4 yang bisa dikirim")
    d = api(token, "post/publish/video/init/", {
        "post_info": {"title": f"{v['title']}\n\n{v['description']}"[:2000], "privacy_level": "SELF_ONLY",
                      "disable_comment": False, "disable_duet": False, "disable_stitch": False,
                      "brand_content_toggle": False, "brand_organic_toggle": False, "is_aigc": True},
        "source_info": {"source": "FILE_UPLOAD", "video_size": len(isi), "chunk_size": len(isi),
                        "total_chunk_count": 1}})
    # Dicatat sebelum file dikirim: kalau putus di tengah, video tidak dikirim dobel.
    catatan[n] = {"judul": v["title"], "publish_id": d["publish_id"], "status": "diproses"}
    simpan_catatan(catatan)
    s, _ = buka(d["upload_url"], isi, {"Content-Type": "video/mp4",
                                       "Content-Range": f"bytes 0-{len(isi) - 1}/{len(isi)}"}, "PUT")
    if s not in (200, 201):
        raise Gagal(f"file {n} ditolak TikTok (HTTP {s})")
    return catat_hasil(token, catatan, n)


def main():
    perintah = sys.argv[1] if len(sys.argv) > 1 else "cek"
    if perintah == "link":
        print("Buka link ini, login ke akun TikTok channel, lalu izinkan:\n")
        print("https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
            "client_key": env("TT_CLIENT_KEY"), "response_type": "code", "scope": "user.info.basic,video.publish",
            "redirect_uri": env("TT_REDIRECT_URI"), "state": "krempeng"}))
        return
    if perintah == "masuk":
        simpan_kunci("tes")  # kode izin cuma sekali pakai, jadi cek penyimpanan dulu
        kode = env("TT_CODE")
        if "code=" in kode:  # boleh tempel seluruh alamat dari browser
            kode = urllib.parse.parse_qs(urllib.parse.urlsplit(kode).query).get("code", [""])[0]
        else:
            kode = urllib.parse.unquote(kode)
        token = minta_token(grant_type="authorization_code", code=kode, redirect_uri=env("TT_REDIRECT_URI"))
        print(f"Login berhasil: @{info_akun(token)['creator_username']}")
        return
    if perintah not in ("cek", "upload"):
        raise Gagal("perintah: link, masuk, cek, atau upload")
    jumlah = max(0, min(int(sys.argv[2]), PAKET)) if perintah == "upload" else 0
    token = login()
    akun = info_akun(token)
    catatan, jadwal = baca_catatan(), json.loads(ambil(JADWAL))
    for n in [n for n, c in catatan.items() if c["status"] == "diproses"]:
        try:
            print(f"{n}: {catat_hasil(token, catatan, n)}")
        except Gagal as e:
            print(f"{n}: belum bisa dicek ({e})")
    antre = [v for _, v in sorted(jadwal.items()) if nomor(v) not in catatan]
    print(f"Login berhasil: @{akun['creator_username']}. {len(antre)} video belum dikirim ke TikTok.")
    masalah = 0
    for i, v in enumerate(antre[:jumlah]):
        if i:
            time.sleep(JEDA)
        hasil = kirim(token, catatan, v)
        masalah += hasil == "gagal"
        print(f"{nomor(v)} {hasil}: {v['title']} {catatan[nomor(v)].get('alasan', '')}".rstrip(), flush=True)
    if masalah:
        raise Gagal(f"{masalah} video ditolak TikTok, alasannya ada di tiktok.json")


if __name__ == "__main__":
    try:
        main()
    except (Gagal, ValueError) as e:
        sys.exit(f"GAGAL: {e}")
