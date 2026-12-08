# Belajar Linux & Jaringan lewat Grey Hack

Setiap bagian di bawah = satu konsep nyata, padanan di game, dan command Linux
sungguhan yang bisa kamu latih di WSL/VM supaya ilmunya nempel.

---

## 1. IP publik vs IP lokal (NAT)

Setiap router di game punya dua wajah:

- `router.public_ip` - alamat yang dilihat internet (di game: `1.2.3.4`)
- `router.local_ip` + `router.devices_lan_ip` - alamat di dalam rumah/kantor
  (`192.168.x.x`)

Itu **NAT** (Network Address Translation): banyak perangkat berbagi satu IP
publik. Konsekuensinya:

- perangkat LAN **tidak bisa** dihubungi langsung dari luar,
- kecuali router meneruskan port tertentu (**port forwarding**).

Latihan nyata:

```bash
ip a                 # alamat lokal kamu
curl -s ifconfig.me  # IP publik kamu (lihat bedanya)
```

Di game, `lan.src` menunjukkan perangkat LAN dan hanya port yang di-forward yang
bisa kamu sentuh dari luar. Ini alasan kenapa sebuah target kadang "ada" tapi
tidak bisa diserang dari internet.

---

## 2. Port dan service

Port = nomor pintu sebuah service. Padanan yang dipakai script:

| Port | Service | Arti |
|---|---|---|
| 21 | FTP | transfer file, sering login lemah |
| 22 | SSH | remote shell terenkripsi |
| 25 | SMTP | mail server |
| 80/8080 | HTTP | web |
| 141/3306-3308 | SQL | database |
| 37777 | CCTV | kamera |

Satu port terbuka = satu service berjalan = satu **permukaan serangan**.

```bash
ss -tulpn              # padanan scan.src di mesin sendiri
nmap -sV -p- 192.168.1.1
```

`router.port_info(port)` mengembalikan `"ssh 1.0.0"` - nama + versi. Versi ini
penting: exploit di game selalu terikat **versi library** tertentu, persis seperti
CVE nyata yang hanya berlaku untuk `OpenSSH 8.2`.

---

## 3. Router, firewall, port forward

`router.firewall_rules` = daftar aturan yang memblokir port dari luar.
Di game, exploit firewall mengembalikan `1` dan membuat portforward bisa
ditambahkan, yaitu mengarahkan port publik ke perangkat LAN - analogi
`iptables -t nat -A PREROUTING -p tcp --dport 8080 -j DNAT --to 192.168.1.10:80`.

Latihan:

```bash
sudo iptables -L -n -t nat
sudo ufw status verbose
```

---

## 4. `/etc/passwd`, hash MD5, dan permission

Format satu baris: `username:password:uid:gid:info:home:shell`

Di game, field password berisi **hash MD5**. Script memanggil
`crypto.decipher(hash)` yang **bukan** brute force: dia mencari apakah hash itu
sudah pernah muncul di dunia game. Sama seperti hash lookup / rainbow table di
dunia nyata.

```bash
cat /etc/passwd
sudo cat /etc/shadow         # hash asli di Linux ada di sini (butuh root)
echo -n "password123" | md5sum
```

Pelajaran penting: server nyata menyimpan **hash**, bukan password. Karena itu
`passwd.src` bisa gagal (`decipher gagal`) - hash random tidak akan pernah
ketemu. Itu bukan bug, itu cara kerja hash.

Permission 3 digit (`rwx`): `chmod 644`, `chmod 755`, `chmod o-wrx`.
File `has_permission("r")` di game = `test -r` di Linux.

---

## 5. Exploit = memory corruption pada service

Alur `pwn.src`:

```
net_use  -> koneksi ke port
dump_lib -> identifikasi library + versi
scan     -> cari memory area berisi bug
scan_address -> daftar nama vulnerability + syaratnya
overflow -> kirim payload, dapat shell
```

Di dunia nyata ini bentuknya:

- buffer overflow di `ftpd` -> eksekusi kode jarak jauh (RCE),
- syarat exploit (jumlah user, library pendukung, user aktif) = mitigasi nyata
  seperti ASLR, stack canary, atau service yang jalan di sandbox,
- hasil `overflow` bertipe `shell` / `computer` / `file` menunjukkan level akses:
  eksekusi kode, ambil objek mesin, atau cuma baca file.

Latihan aman (jangan di mesin orang):

```bash
# di VM sendiri
python3 -m http.server 8080
nc -lvnp 4444
```

---

## 6. Privilege escalation

Shell pertama biasanya **user biasa** (di test Mock: `ingussin`). Root didapat dengan:

1. baca `/etc/passwd` -> dapat hash user lain (sering tidak bisa kalau bukan root),
2. decipher -> password plaintext,
3. `get_shell.connect_service(ip, 22, "root", password)` -> shell root lewat SSH.

Nyata: `sudo -l`, `find / -perm -4000`, CVE kernel (DirtyPipe, PwnKit).

Ironi yang perlu dipahami: sering kali `/etc/passwd` tidak bisa dibaca user biasa,
jadi jalur "baca hash" baru terbuka **setelah** dapat root. Di situlah seni
memilih vulnerability (yang menghasilkan `computer` atau `shell` root).

---

## 7. Log, jejak, dan forensik

`clean.src` menghapus:

```
/var/log/auth.log  /var/log/syslog  /var/log/kern.log
/var/log/lastlog   /var/log/wtmp    /var/log/btmp
~/.bash_history
```

Nyata:

```bash
sudo lastlog; last; who
journalctl -u ssh --since today
```

Pelajaran: setiap login dan perintah meninggalkan jejak. `wtmp/lastlog = 0 bytes`
di mesin yang baru saja dipakai adalah tanda bahaya bagi investigator (di game:
admin bisa melacak IP dan memblokir kamu). Jadi "bersih-bersih" pun punya pola
yang bisa dideteksi - konsep **anti-forensik** dan mengapa log terpusat
(remote syslog) lebih kuat.

---

## 8. Wi-Fi: handshake dan cracking

`wifi.src` menjalankan urutan:

```
airmon("start", "wlan0")   -> monitor mode  = airmon-ng start wlan0
aireplay(bssid, essid)     -> tangkap paket = aireplay-ng --deauth / airodump
aircrack("file.cap")       -> crack        = aircrack-ng file.cap
connect_wifi(...)          -> join         = nmcli dev wifi connect
```

Kenapa crack bisa berhasil di dunia nyata: WPA handshake 4-way menyimpan material
yang bisa diuji offline terhadap kamus password. Kalau password ada di kamus,
hashcat menang. Karena itu password panjang + acak = pertahanan nyata, bukan
"ganti password tiap bulan".

---

## 9. Quirk compiler GreyScript in-game

Bukan soal Linux, tapi biaya waktunya nyata. Compiler di dalam game **lebih ketat**
daripada Greybel:

- **Literal list harus satu baris.** Menulis `["a",\n"b"]` menghasilkan
  `Compiler Error: got EOL where Comma or RSquare is required`.
- **`File` tidak punya `.name`.** Ambil nama dari `.path()` lalu pecah dengan
  `split("/")`. Properti `.size` juga belum terbukti ada — jangan diandalkan.
- **`get_content()` pada berkas biner tidak mengembalikan `null`** — dia
  mengembalikan string `can't open <path>. Binary file.` Periksa isinya, jangan
  hanya memeriksa `null`, kalau tidak pesan error itu akan tersimpan sebagai
  isi cadangan.
- **`touch(path, nama)` argumen keduanya nama berkas**, isi ditulis lewat
  `set_content()`.
- **`split()` berbasis regex** — jangan pakai `|` sebagai pemisah (berarti "atau").
  Aman: `;`, `:`, `char(10)`.
- **`return` di top-level tidak menghentikan eksekusi** — bungkus dengan `if/else`.

## 10. Cheat sheet: game vs Linux nyata

| Game (GreyScript) | Linux nyata | Catatan |
|---|---|---|
| `get_router(ip).used_ports` | `nmap -p- ip` | daftar port |
| `router.port_info(port)` | `nmap -sV` | nama + versi service |
| `router.devices_lan_ip` | `arp -a` / `ip neigh` | perangkat satu LAN |
| `computer.File("/etc/passwd").get_content` | `cat /etc/passwd` | baca file |
| `file.set_content(x)` | `echo x > file` | tulis file |
| `file.chmod("w+r")` | `chmod` | permission |
| `shell.launch("/bin/ls")` | `./program` | eksekusi |
| `file.get_files` | `ls -la` | isi folder |
| `computer.show_procs` | `ps aux` | proses jalan |
| `computer.network_gateway` | `ip route` | gateway |
| `crypto.decipher(hash)` | `hashcat -m 0 hash.txt wordlist` | crack hash |
| `metaxploit.net_use` | `nc ip port` | buka koneksi |
| `lib.overflow(...)` | `msfconsole run` | jalankan exploit |

---

## 11. Urutan belajar yang disarankan

1. Main singleplayer, jalankan `scan.src` ke router acak sampai paham arti tiap
   baris output.
2. Buka `pwn.src`, baca blok `vulnsOf` dan loop `overflow` sampai paham kenapa
   satu vulnerability bisa gagal sementara yang lain berhasil.
3. Di VM Linux: bikin user, lihat `/etc/passwd` + `/etc/shadow`, coba `chmod`,
   coba `ssh` lokal (`ssh localhost`).
4. Baru masuk MMO: di sana log, IP, dan kesabaran orang lain adalah variabel
   nyata.
