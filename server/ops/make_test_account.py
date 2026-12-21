import sqlite3, json, shutil, time

DB = "/opt/anothereidos-server/data/ae.db"
shutil.copy(DB, "/opt/anothereidos-server/data/ae.db.bak-testacct-%d" % int(time.time()))
master = json.load(open("/opt/anothereidos-server/master-bundle.json"))["ret"]
c = sqlite3.connect(DB)
u = "AIDEmdYJ"
chapters = master["master_chapters"]; units = master["master_units"]
equips = master["master_equipments"]; items = master["master_items"]
print("chapters", len(chapters), "units", len(units), "equips", len(equips), "items", len(items))

c.executemany("INSERT OR REPLACE INTO quest_progress(uuid,chapter_id,status) VALUES(?,?,5)",
              [(u, ch["id"]) for ch in chapters])

existing = {r[0] for r in c.execute("SELECT unit_id FROM player_units WHERE uuid=?", (u,))}
now = int(time.time())
c.executemany(
    "INSERT INTO player_units(uuid,unit_id,exp,bonds,possession,promotion_num,limit_break_num,skill_levels,favorite,created_at) VALUES(?,?,0,0,1,0,0,'1,1,1',0,?)",
    [(u, un["id"], now) for un in units if un["id"] not in existing])

def insert_row(table, row):
    cols = [k for k in row]
    ph = ",".join("?" * len(cols))
    c.execute("INSERT INTO %s(%s) VALUES(%s)" % (table, ",".join(cols), ph), [row[k] for k in cols])

ecols = [r[1] for r in c.execute("PRAGMA table_info(player_equipments)")]
eid_col = "equipment_id" if "equipment_id" in ecols else ecols[2]
existing_e = {r[0] for r in c.execute("SELECT %s FROM player_equipments WHERE uuid=?" % eid_col, (u,))}
for e in equips:
    if e["id"] in existing_e:
        continue
    row = {"uuid": u, eid_col: e["id"], "exp": 0, "possession": 1, "promotion_num": 0,
           "limit_break_num": 0, "skill_levels": "", "favorite": 0, "created_at": now}
    insert_row("player_equipments", {k: v for k, v in row.items() if k in ecols})

icols = [r[1] for r in c.execute("PRAGMA table_info(player_items)")]
existing_i = {r[0] for r in c.execute("SELECT item_id FROM player_items WHERE uuid=?", (u,))}
for it in items:
    if it["id"] in existing_i:
        continue
    row = {"uuid": u, "item_id": it["id"], "qty": 99, "expiring": 0}
    insert_row("player_items", {k: v for k, v in row.items() if k in icols})

c.execute("UPDATE players SET level=100, exp=999999, stamina=999, doller=9999999, dvs=9999999 WHERE uuid=?", (u,))

top = sorted(units, key=lambda x: -x.get("rarity", 0))[:5]
# unit_list / partner_id / supporter_id are UnitIDs (master unit_id),
# NOT player_units row ids (client looks characters up by UnitID).
unitids = [str(un["id"]) for un in top]
c.execute("INSERT OR REPLACE INTO parties(uuid,number,name,unit_list,equipment_list) VALUES(?,1,'test',?,'')",
          (u, ",".join(unitids)))
c.execute("UPDATE players SET partner_id=?, supporter_id=?, partner_rank=1 WHERE uuid=?",
          (int(unitids[0]), int(unitids[0]), u))
c.commit()
print("quest rows", c.execute("SELECT COUNT(*) FROM quest_progress WHERE uuid=?", (u,)).fetchone())
print("unit rows", c.execute("SELECT COUNT(*) FROM player_units WHERE uuid=?", (u,)).fetchone())
print("equip rows", c.execute("SELECT COUNT(*) FROM player_equipments WHERE uuid=?", (u,)).fetchone())
print("item rows", c.execute("SELECT COUNT(*) FROM player_items WHERE uuid=?", (u,)).fetchone())
print("party", unitids)
