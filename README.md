# Grey Hack - Script Pack (belajar sambil main)

Kumpulan script GreyScript untuk mempercepat loop permainan **tanpa** menghilangkan
bagian belajarnya: recon -> exploit -> loot -> eskalasi -> bersihkan jejak.

Semua script ditulis untuk **in-game GreyScript** (MiniScript), bukan Greybel
`#import`, jadi bisa langsung di-paste ke editor di dalam game.

Status verifikasi:

- Sintaks: **lolos compiler GreyScript asli** (`greybel build`, 0 error).
- Logika: dijalankan di **environment Mock** Greybel (dunia simulasi dengan router,
  port, library, dan vulnerability sungguhan) sampai dapat `shell` + loot bank.
- `wifi.src`: alur airmon/aireplay/aircrack belum diuji di dunia nyata game.

## Isi

| File | Fungsi | Analogi Linux nyata |
|---|---|---|
| `src/scan.src` | recon 1 IP: public/local IP, kernel, firewall, port + banner service | `nmap -sV` |
| `src/lan.src` | peta semua perangkat di belakang router + port terbukanya | `nmap -sn 192.168.1.0/24`, `arp -a` |
| `src/pwn.src` | auto exploit semua port -> shell -> loot `/etc/passwd`, `Bank.txt`, `Mail.txt` -> eskalasi ssh root | `searchsploit` + metasploit |
| `src/passwd.src` | baca `/etc/passwd` lokal + decipher semua hash | `cat /etc/passwd` + john |
| `src/clean.src` | hapus log & history di mesin tempat script jalan | `shred -u /var/log/auth.log`, `history -c` |
| `src/wifi.src` | crack WPA jaringan sekitar lalu sambung otomatis | `airmon-ng`, `aireplay-ng`, `aircrack-ng` |
| `src/mine.src` | menu interaktif: recon / map / pwn / korban / clean / dec, plus cache target | satu pintu untuk semuanya |
| `src/gt.src` | grep dari dalam GreyScript | `grep` |
| `src/backup.src` | cadangkan berkas penting ke home sebelum ganti hardware / reinstall | `tar czf backup.tar.gz`, `rsync` |

## `backup`

`backup` tanpa argumen membuat cadangan bernomor, `backup list` melihat daftar,
`backup set` menampilkan berkas yang masuk daftar, `backup restore <n>` memulihkan.

Daftar bawaannya: `mine`, `targets.db`, `metaxploit.so`, `crypto.so`, `librshell.so`,
`libssh.so`, `rshelld`, `rshelld.conf`. Bisa diubah lewat `~/backup.conf`
(satu path per baris, `#` untuk komentar).

Cadangan disimpan sebagai **berkas datar** di home (`bak-<n>-<path>`) plus satu
`bak-<n>-manifest.txt`, bukan folder baru — supaya tidak bergantung pada pembuatan
direktori. Berkas biner yang tidak bisa dibaca lewat API File akan ditandai `biner`
pada manifest, dan harus diambil ulang lewat `apt` atau `scp`.

## `mine` (versi 2)

Menu `mine` tanpa argumen, atau langsung: `mine recon <ip>`, `mine map <ip>`,
`mine pwn <ip> [port]`, `mine korban`, `mine clean`, `mine dec <hash>`.

Yang membedakannya dari kumpulan script lepas:

- **Cache target** di `targets.db` (satu baris: `ip|port|area|vuln`). Setelah satu
  serangan sukses, kombinasi itu dicatat; serangan berikutnya ke mesin yang sama
  langsung menembak `overflow(area, vuln)` **tanpa scan ulang**.
- **`mine korban`** menampilkan daftar mesin yang sudah dikuasai, tinggal pilih nomor.
- **`mine deploy <ip> [port] <user@pass>`** masuk lewat `connect_service` (boleh port
  non-standar), lalu unggah `mine` + `metaxploit.so` + `crypto.so` dengan `scp`.
  Selesai pivot tanpa perlu terminal interaktif.
- **`mine dec <hash>` punya cache** di `~/Hashes.txt`. `decipher` mahal, jadi hash
  yang sudah dipecahkan tidak diulang.
- **`mine bounce <router> [port] <lan-ip>`** menjalankan exploit router dengan
  inject LAN IP. Hasilnya `computer` object untuk mesin di belakang router —
  inilah jalan menembus `DENY Any Any Any` tanpa port forward.
- `mine recon`/`map` sekarang menampilkan **LAN tujuan** setiap port forward
  lewat `get_lan_ip()`.
- `pwn` mengenali hasil overflow berupa `file`, firewall terbuka, dan password
  berubah, bukan hanya `shell`/`computer`.
- **`mine topo`** menyimpan seluruh topologi dan kredensial di satu `topo.db`
  dengan format `ip;user:pass;peran;catatan`. Menu `9`, atau:
  `mine topo 10.0.5.1 root:12345 router "bounce dari 192.168.1.1"`.
- Hasil bounce berupa `file` kini dicatat dan objeknya disimpan, supaya
  `mine baca <ip> <path>` bisa menjelajah isi folder tersebut.
- **`mine sesi`** / menu `11` menjalankan bounce lalu berkali-kali `baca`
  dalam satu proses. Objek hasil exploit tetap aktif, jadi `mine` tidak perlu
  dipasang di mesin korban.
- **`mine sync <ip> [port] <user@pass>`** menyatukan data yang bertebaran:
  menarik `/root/targets.db` dan `/root/topo.db` dari server pusat, lalu
  mengirim salinan gabungan dari mesin tempat script dijalankan. `deploy`
  juga ikut mengunggah kedua DB ke mesin baru.
- **`mine clean` tidak menghapus `system.log`.** Di Grey Hack file itu dikelola
  aplikasi, isinya ditulis ulang setiap ada event, jadi `rm` tidak berpengaruh.
  Pembersihan hanya bisa lewat `LogViewer.exe`, dan hanya berguna melawan
  *passive trace* (lihat `BELAJAR.md`).

## Cara pasang (di dalam game)

Di Grey Hack **tidak ada `nano`/`vim`** - editor bawaan game adalah aplikasi
grafis: `CodeEditor.exe` (untuk script) dan `Notepad.exe` (untuk teks).

1. Buka **Desktop -> CodeEditor** (atau jalankan `/usr/bin/CodeEditor.exe` dari
   Terminal).
2. Buat file baru, simpan dengan path lengkap, misal
   `/home/<user>/script/scan.src` lalu paste isi file dari folder ini.
   `Ctrl+S` untuk simpan. Ulangi untuk tiap script.
3. **Wajib compile** - di game ini file `.src` tidak bisa dieksekusi langsung
   (`scan.src is not an executable file`). Binary = nama file tanpa `.src`:
   ```
   cd /home/<user>/script
   build /home/<user>/script/scan.src /home/<user>/script
   ```
   Sukses = tercetak `build successful.`. Ulangi untuk semua file: `lan`, `pwn`,
   `passwd`, `clean`, `wifi`.
4. Jalankan:
   ```
   ./scan 1.2.3.4
   ```

Catatan:

- Kalau `build` ditolak karena permission (`/bin/build` hanya `rwxr-xr--`),
  jalankan Terminal sebagai root atau pakai tombol compile di CodeEditor.
- `chmod` di game formatnya `chmod u+x <file>` (referensi `u/g/o` wajib
  disebut), bukan `chmod +x`.
- Nama file harus alfanumerik pendek; `.src` tetap disimpan walau sudah
  di-compile, jadi aman untuk edit ulang.
- Kalau paste terpotong (ada batas ukuran teks di editor), pecah file atau
  kirim lewat `scp` dari komputer lain di game.

## Alur main yang efisien

```
/root/scan <ip-router>          # lihat port & service
/root/lan  <ip-router>          # perangkat apa saja di LAN itu
/root/pwn  <ip-target>          # serang semua port, loot otomatis
```

`pwn` mencetak ringkasan: port, nama vulnerability, memory area yang berhasil,
lalu daftar `user : password` hasil decipher dan isi `Bank.txt`/`Mail.txt`.
Kalau dapat password `root`, script otomatis coba `ssh` root (port 22).

Setelah masuk terminal target:

```
/root/clean        # bersihkan log & history
/root/passwd       # lihat + decipher /etc/passwd mesin ini
```

## Detail pemakaian

```
scan.src <ip>
lan.src  <ip-router>
pwn.src  <ip>                 # semua port terbuka
pwn.src  <ip> <port>          # satu port saja
pwn.src  <ip> <port> <extra>  # argumen ke-3 overflow (password baru / LAN IP)
passwd.src
clean.src
wifi.src [ack-awal]            # default 3000, naik otomatis ke 6000 & 12000
```

Kenapa `wifi.src` memakai API `crypto.aireplay(bssid, essid, maxAcks)` dan bukan CLI
`aireplay`: CLI-nya tidak punya opsi jumlah ACK (selalu sampai Ctrl+C), sedangkan
API bisa berhenti sendiri setelah N ACK. Dengan begitu script bisa menaikkan budget
ACK bertahap sampai handshake cukup, tanpa dibayangi Ctrl+C.

## Bagaimana `pwn` bekerja (dan kenapa berguna untuk belajar)

1. `metaxploit.net_use(ip, port)` - buka sesi ke service, seperti membuka koneksi
   TCP ke port target.
2. `netSession.dump_lib` - ambil library yang dipakai service itu (`libftp.so`,
   `libssh.so`, `kernel_router.so`, ...). Ini analogi `nmap -sV` yang mengenali
   versi software.
3. `metaxploit.scan(lib)` - cari memory area yang mengandung bug.
4. `metaxploit.scan_address(lib, area)` - daftar `Unsafe check` (nama
   vulnerability) + syarat yang harus terpenuhi.
5. `lib.overflow(area, vuln)` - jalankan exploit. Hasilnya bisa `shell`,
   `computer`, `file`, `number`, atau `null` (gagal karena syarat tidak terpenuhi).

Kegagalan yang paling sering muncul di game bukan "script salah", tapi syarat
vulnerability: jumlah user kurang, butuh library lain dengan versi tertentu,
port-forward belum ada, atau tidak ada user aktif. Script sengaja mencetak semua
syarat itu lewat `scan_address` supaya kamu bisa membaca dan menyimpulkannya
sendiri.

## Catatan

- Semua ini untuk game. Tidak ada hubungan, kode, atau teknik yang bisa dipakai
  ke jaringan sungguhan.
- `metaxploit.so` dan `crypto.so` dicari di `/lib`, kalau tidak ada dicari di
  folder tempat script dijalankan (portable lib).
- Materi belajar Linux & jaringan yang dipakai script ini dirangkum di
  [BELAJAR.md](BELAJAR.md).
