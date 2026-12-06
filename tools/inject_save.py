#!/usr/bin/env python3
"""Inject GreyScript .src files straight into a Grey Hack save (GreyHackDB.db).

Format yang sudah diverifikasi secara empiris pada save nyata:
  - Files.ID  = md5 hexlower(Content), Content disimpan sekali (content-addressed)
  - Files.refCount = jumlah node file yang menunjuk ID tersebut
  - FileSystem (kolom Computer.FileSystem, JSON) menyimpan pohon folder/file;
    tiap node file punya field ID -> menunjuk ke Files.ID

Pemakaian:
  python inject_save.py --db <GreyHackDB.db> --verify
  python inject_save.py --db <GreyHackDB.db> --inject [--overwrite] [--dry]
"""
import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys

SRC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
TARGET_DIR = "Script"          # folder in-game tujuan, dicari case-insensitive
TARGET_FILES = ["scan.src", "lan.src", "pwn.src", "passwd.src", "clean.src", "wifi.src"]


def game_running():
    try:
        out = subprocess.run(["tasklist"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return None
    return "Grey Hack.exe" in out


def load_player(con):
    row = con.execute("select ID, FileSystem from Computer where IsPlayer=1").fetchone()
    if not row:
        sys.exit("player computer not found")
    return row[0], json.loads(row[1])


def md5(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def find_folder(node, name, path=""):
    cur = node.get("nombre", "")
    p = path + "/" + cur if cur else path
    if cur.lower() == name.lower() and not node.get("files") is None:
        return node, p
    for key in ("folders", "files"):
        for child in node.get(key) or []:
            hit = find_folder(child, name, p)
            if hit:
                return hit
    return None


def template_node(folder):
    """Ambil node .src yang sudah ada sebagai cetakan field (tahan beda versi game)."""
    for f in folder.get("files") or []:
        if str(f.get("nombre", "")).endswith(".src"):
            return f
    return None


def inject(db, overwrite=False, dry=False):
    con = sqlite3.connect(db)
    comp_id, fs = load_player(con)
    hit = find_folder(fs, TARGET_DIR)
    if not hit:
        sys.exit("folder '%s' tidak ditemukan di save" % TARGET_DIR)
    folder, path = hit
    tpl = template_node(folder)
    if not tpl:
        sys.exit("tidak ada file .src sebagai contoh di %s" % path)

    existing = {str(f.get("nombre")): f for f in folder.get("files") or []}
    plan, skipped = [], []

    for name in TARGET_FILES:
        src_path = os.path.join(SRC_DIR, name)
        if not os.path.exists(src_path):
            skipped.append((name, "file lokal tidak ada"))
            continue
        with open(src_path, "r", encoding="utf-8", newline="") as fh:
            content = fh.read().replace("\r\n", "\n").replace("\r", "\n")
        final = name
        if name in existing and not overwrite:
            base, ext = os.path.splitext(name)
            final = base + "_new" + ext
        node = json.loads(json.dumps(tpl))       # deep copy cetakan
        node["nombre"] = final
        node["ID"] = md5(content)
        node["size"] = len(content.encode("utf-8"))
        node["isBinario"] = False
        node["typeFile"] = 0
        node["allowImport"] = False
        node["symlink"] = ""
        node["comando"] = ""
        node["process"] = ""
        node["serverPath"] = ""
        node["missionID"] = ""
        node["isDefaultContent"] = False
        node["saved"] = True
        node["desc"] = None
        node["passEncrypt"] = ""
        if isinstance(node.get("permisos"), dict):
            node["permisos"]["permisos"] = "-rwxr-xr-x"
        plan.append((final, content, node))

    print("target : %s" % path)
    print("cetakan: %s" % tpl.get("nombre"))
    for final, content, _ in plan:
        print("  %-14s %6d byte  md5=%s" % (final, len(content.encode()), md5(content)[:12]))
    for name, why in skipped:
        print("  SKIP %-10s %s" % (name, why))

    if dry:
        print("\n[dry] tidak ada yang ditulis")
        return

    for final, content, node in plan:
        fid = node["ID"]
        row = con.execute("select refCount from Files where ID=?", (fid,)).fetchone()
        if row:
            con.execute("update Files set refCount=? where ID=?", (row[0] + 1, fid))
        else:
            con.execute("insert into Files (ID, Content, refCount) values (?,?,1)", (fid, content))

        files = folder.setdefault("files", [])
        replaced = False
        for idx, old in enumerate(files):
            if str(old.get("nombre")) == final:
                # kurangi refCount isi lama kalau tidak dipakai node lain
                old_id = old.get("ID")
                if old_id and old_id != fid:
                    still = any(str(f.get("ID")) == old_id for j, f in enumerate(files) if j != idx)
                    if not still:
                        con.execute("update Files set refCount=max(refCount-1,0) where ID=?", (old_id,))
                files[idx] = node
                replaced = True
                break
        if not replaced:
            files.append(node)

    con.execute("update Computer set FileSystem=? where ID=?", (json.dumps(fs), comp_id))
    con.commit()
    con.close()
    print("\nselesai: %d file ditulis ke DB" % len(plan))


def verify(db):
    con = sqlite3.connect(db)
    _, fs = load_player(con)
    hit = find_folder(fs, TARGET_DIR)
    if not hit:
        sys.exit("folder tidak ditemukan")
    folder, path = hit
    print("== %s" % path)
    for f in folder.get("files") or []:
        fid = f.get("ID")
        content = con.execute("select Content from Files where ID=?", (fid,)).fetchone()
        body = content[0] if content else None
        print("  %-16s size=%-7s perms=%-11s isi=%s byte%s" % (
            f.get("nombre"),
            f.get("size"),
            (f.get("permisos") or {}).get("permisos"),
            len(body) if body is not None else "MISSING",
            "" if body else "  <-- KOSONG",
        ))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--inject", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--force", action="store_true", help="lewati cek game berjalan")
    a = ap.parse_args()

    if a.inject:
        if not a.force:
            running = game_running()
            if running:
                sys.exit("Grey Hack masih jalan. Save & Exit dulu (atau pakai --force).")
        if not a.dry:
            bak = a.db + ".bak"
            shutil.copy2(a.db, bak)
            print("backup: %s" % bak)
        inject(a.db, a.overwrite, a.dry)
    if a.verify:
        verify(a.db)


if __name__ == "__main__":
    main()
