import sqlite3, json, shutil, time, sys

DB = "/opt/anothereidos-server/data/ae.db"
shutil.copy(DB, "/opt/anothereidos-server/data/ae.db.bak-testacct-%d" % int(time.time()))
master = json.load(open("/opt/anothereidos-server/master-bundle.json"))["ret"]
c = sqlite3.connect(DB)
u = sys.argv[1] if len(sys.argv) > 1 else "AIDEmdYJ"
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

# Party selection: BattleUnitData.LoadUnitData keys units by internal
# character/animation name, so two forms of one character in a party
# crash battle init ("same key ... barboros"). Pick highest rarity
# with distinct display names (LocalizeCharacter EN, id = unit_id*100),
# a BSP_<id>_* battle sprite in the catalog, and id < 90000 (9xxxx
# special forms can collide on animation key despite distinct names,
# e.g. rashooni, and may lack BSP_<id>_0).
UNIT_NAMES = {1: 'Gaia', 2: 'Gaia', 1001: 'Goblin Archer', 1002: 'Goblin Fighter', 1003: 'Goblin Rider', 1004: 'Aerial Goblin', 1005: 'Mage Goblin', 1006: 'Pays Blanc Archer', 1007: 'Pays Blanc Soldier', 1008: 'Pays Blanc Sorcerer', 1009: 'Bandit Ballista', 1010: 'Gambler', 1011: 'Casino Security', 1012: 'Farm Staff', 1013: 'Milk-Addicted Adventurer', 1014: 'Orc Shooter', 1015: 'Orc Swordsman', 1016: 'Orc Mage', 1017: 'Orc Guard', 1018: 'Rogue Adventurer', 1019: 'Androgenizer V', 1020: 'Androgenizer G', 1021: 'Androgenizer H', 1022: "Santa's Army Member", 1023: "Santa's Army Member", 1024: 'Snow Rabbit Tribe Fighter', 1025: 'Unlucky Adventurer', 1026: 'Gossiping Adventurer', 1027: 'Apprentice Worker', 1028: 'Sauna-Loving Adventurer', 1029: 'Magical Beast-Loving Adventurer', 1030: 'Hot-Spring Doorkeeper', 1031: 'Hot-Spring Fox', 1032: 'Hot-Spring Red Demon', 1033: 'Spades', 1034: 'Clubs', 1035: 'Hearts', 1036: 'Diamonds', 2001: 'Pirate Medic', 2002: 'Pirate Swordsman', 2003: 'Pirate Musketeer', 2004: 'Pirate Sorcerer', 2005: 'Obsidonian Imperial Halberdier', 2006: 'Obsidonian Imperial Cavalry Soldier', 2007: 'Obsidonian Imperial Archer', 2008: 'Imperial Artillery Soldier', 2009: 'Mummy', 2010: 'Mage Mummy', 2011: 'Archer Mummy', 2012: 'Large Mummy', 2013: 'Red Ninja', 2014: 'Blue Ninja', 2015: 'Light Ninja', 2016: 'Dark Ninja', 2017: 'Snow Wolf', 2018: 'Snow Bandit', 2019: 'Servant', 2020: 'Servant Guard', 2021: 'Servant Sorcerer', 2022: 'Steam Merchant', 2023: 'Worker', 2024: 'Golem Engineer', 2025: 'Seahorse', 2026: 'Electric Eel', 2027: 'Octopoid Sea Dweller', 2028: 'Company Employee', 2029: 'Rookie Hunter', 2030: 'Einherjar', 3001: 'Arcana', 3002: 'Elaine', 3003: 'Gymnos', 3004: 'Dyne', 3005: 'Baran', 3006: 'Bantu', 3007: 'Flet', 3008: 'Charlotte', 3009: 'Yurt', 3010: 'Robin', 3011: 'Amorey', 3012: 'Seals', 3013: 'Kongoh', 4001: 'Kagura', 4002: 'Karetovi', 4003: 'Lute', 4004: 'Thorkell', 4005: 'Nitro', 4006: 'Patty', 4007: 'Fu', 4008: 'Pugi', 4009: 'Rai', 4010: 'Leonhart', 4011: 'Ornis', 4012: 'Alec', 4013: 'Lisa', 4014: 'Walther', 4015: 'Kazard', 5001: 'Rook', 5002: 'Sol', 5003: 'Brute', 5004: 'Hulk', 5005: 'Wrecker', 5006: 'Morgan', 5007: 'Yabsakha', 5008: 'Ragnar', 5009: 'Romanes', 5010: 'Sarutobi', 5011: 'Hanzo', 5012: 'Harimau', 5013: 'Stalon', 5014: 'Barlitz', 5015: 'Corca', 5016: 'Rothhart', 5017: 'Beelzebub', 5018: 'Hellion', 5019: 'Gordov', 5020: 'Dward', 5021: 'Pius', 5022: 'Fu', 5023: 'Rai', 5024: 'Jalam', 5025: 'Nitro', 5026: 'Billford', 5027: 'Sigvaldi', 5028: 'Baccarat', 5029: 'Kancrow', 5030: 'Karetovi', 5031: 'Yuno', 5032: 'Folker', 5033: 'Hellion', 5034: 'Maxtla', 5035: 'Lucifer', 5036: 'Volund', 5037: 'Pollon & Orta', 5038: 'Hybris', 5039: 'Gaoh', 5040: 'Scavand(Abandoned)', 5041: 'Leonhart', 5042: 'Harold', 5043: 'Yaqut', 5044: 'Solvé', 5045: "Ala' ad-Din", 5046: 'Rook', 5047: 'Sebek', 5048: 'Domino', 5049: 'Edgar', 5050: 'Xiaolong', 5051: 'Habaki', 5052: 'Corca', 5053: 'Lyon', 5054: 'Bakoo', 5055: 'Orion', 5056: 'Spica', 5057: 'Thomas', 5058: 'FullHouse', 5059: 'Brute', 5060: 'Eternion', 5061: 'Goh', 5062: 'Bionic Golem γ', 5063: 'Bionic Golem θ', 5064: 'Dion', 5065: 'Forte', 5066: 'Siddeley', 5067: 'Gamela', 5068: 'Dakkar', 5069: 'Garold', 5070: 'Tilikum', 5071: 'Evil Bashkar', 5072: 'Rougarou', 5073: 'Bulkski', 5074: 'Anagura', 5075: 'Sven', 5076: 'Chabeau', 5077: 'Todolf', 5078: 'Zacharoff', 5079: 'Farouk', 5080: 'Solvé', 5081: 'Jigoro', 5082: 'Ginji', 5083: 'Momiji', 5084: 'Rikufune', 5085: 'King', 5086: "Lyon's Dad", 5087: 'Ivar', 5088: 'Dunk', 5089: 'Dickert', 5090: 'Alcyon', 5091: 'Calhoun', 5092: 'Phegor', 5093: 'Ilfait', 5094: 'Theodor', 5095: 'Domay', 5096: 'Hurricane & Tuff', 5097: 'Rabirou', 5098: 'Hifumi', 5099: 'Wilder', 5100: 'Gallium', 5101: 'Eidolon', 5102: 'Sanders', 5103: 'Finn', 5104: 'Freja', 5105: 'Foras', 5106: 'Seiji', 5107: 'Jeff', 5108: 'El Goliat', 5109: 'Enma', 5110: 'Akuro', 5111: 'Kashi', 5112: 'Tsukimaru', 5113: 'Pius', 5114: 'Sputnik', 5115: 'Bolt', 5116: 'Dohnadohna', 5117: 'Rydeen', 5118: 'Thomas', 5119: 'Tuff', 5120: 'Oriharu', 5121: 'Thoma', 5122: 'Crate', 5123: 'Crackatuc', 6001: 'Jinnosuke', 6002: 'Zacharoff', 6003: 'Siddeley', 6004: 'Jalam', 6005: 'Theodor', 6006: 'Thomas', 6007: 'Bashkar', 6008: 'Bart', 6009: 'Billford', 6010: 'Edgar', 6011: 'Rasho', 6012: 'Pino', 6013: 'Dakkar', 6014: 'Volund', 6015: 'Equus', 6016: 'Jade', 6017: 'Kafka', 6018: 'Hellion', 6019: 'Amorey', 6020: 'Rougarou', 6021: 'Anima', 6022: 'Azmond', 6023: 'Forte', 6024: 'Leonhart', 6025: 'Hanzo', 6026: 'Flet', 6027: 'Brute', 6028: 'Ragnar', 6029: 'Pugi', 6030: 'Lute', 6031: 'Rook', 6032: 'Gymnos', 6033: 'Dyne', 6034: 'Jinnosuke', 6035: 'Rasho', 6036: 'Baron', 6037: 'Corca', 6038: 'Nitro', 6039: 'Dion', 6040: 'Atmos', 6041: 'Lucifer', 6042: 'Kafka', 6043: 'Folker', 6044: 'Yuno', 6045: 'Gamela', 6046: 'Baran', 6047: 'Azmond', 6048: 'Romanes', 6049: 'Sebek', 6050: 'Jalam', 6051: 'Stalon', 6052: 'Zacharoff', 6053: 'Bart', 6054: 'Thorkell', 6055: 'Patty', 6056: 'Scavand', 6057: 'Sinbad', 6058: 'Yabsakha', 6059: 'Seals', 6060: 'Walther', 6061: 'Barlitz', 6062: 'Baccarat', 6063: 'Billford', 6064: 'Tengo', 6065: 'Kongoh', 6066: 'Fu', 6067: 'Rai', 6068: 'Chabeau', 6069: 'Yuno', 6070: 'Charlotte', 6071: 'Pius', 6072: 'Arcana', 6073: 'Magritte', 6074: 'Allert', 6075: 'Domay', 6076: 'Mammon', 6077: 'Yaqut', 6078: 'Solvé', 6079: 'Ittetsu', 6080: 'Zed', 6081: 'Hulk', 6082: 'Marion', 6083: 'Bonvoy', 6084: 'Amorey', 6085: 'Robin', 6086: 'Sigvaldi', 6087: 'Orta & Pollon', 6088: 'Gordov', 6089: 'Hagane', 6090: 'Dward', 6091: 'Lyon', 6092: 'Harold', 6093: 'Hamamsh', 6094: 'Alec', 6095: 'Habaki', 6096: 'Kagura', 6097: 'Xiaolong', 6098: 'FullHouse', 6099: 'Tetsubo', 6100: 'Wrecker', 6101: 'Ragnar', 6102: 'Sigvaldi', 6103: 'Proteo', 6104: 'Sol', 6105: 'Flet', 6106: 'Barboros', 6107: 'Magritte', 6108: 'Folker', 6109: 'Thorkell', 6110: 'Patty', 6111: 'Gaoh', 6112: 'Kancrow', 6113: 'Bakoo', 6114: 'Mirage', 6115: 'Bulkski', 6116: 'Zed', 6117: 'Diesel', 6118: 'Sven', 6119: 'The Barecheeked Thief', 6120: 'Todolf', 6121: 'Baron', 6122: 'Orion', 6123: 'Hellios', 6124: 'Spica', 6125: 'Manji', 6126: 'Hurricane & Tuff', 6127: 'Chabeau', 6128: 'Lyon', 6129: 'Hikaru ☆ Gen-jigoro', 6130: 'Mr. Gin', 6131: 'Dunk', 6132: 'Oswald', 6133: 'Faegar', 6134: 'Tengo', 6135: 'Bonvoy', 6136: 'Cozey', 6137: 'Gaia', 6138: 'Mayhem', 6139: 'Dward', 6140: 'Fafnir', 6141: 'Maharajan', 6142: 'Dyne', 6143: 'Noah', 6144: 'Jade', 6145: 'Federicus', 6146: 'Dion', 6147: 'Dickert', 6148: 'Calhoun', 6149: 'Anagura', 7001: 'Barboros', 7002: 'Barboros', 90001: 'Gaia', 92024: 'Tuxedo Golem', 93013: 'Kongoh', 95011: 'Basho', 95028: 'Spy Bot', 95029: 'Purification Doll', 95033: 'Shadow Kerberos', 95037: 'Pollon & Orta', 95038: 'Hybris', 95061: 'Goh', 95089: 'Dickert', 95097: 'Bezalel', 95099: 'Wilder', 96011: 'Rasho', 96020: 'Rougarou', 96021: 'Sapling of Recovery', 96025: 'Basho', 96044: 'Yuno', 96057: 'Sinbad', 96058: 'Yabsakha', 96059: 'Mirage Seals', 96063: 'Bonvoy', 96079: 'Ittetsu', 96080: 'Zed', 96087: 'Orta & Pollon', 96089: 'Hagane', 96096: 'Karou', 96103: 'Proteo', 96116: 'Zed', 97001: 'Barboros (Transformed)', 97002: 'Barboros', 98001: 'Alec', 106063: 'Marion'}
BSP_UNITS = set([1, 2, 1001, 1002, 1003, 1004, 1005, 1006, 1007, 1008, 1009, 1010, 1011, 1012, 1013, 1014, 1015, 1016, 1017, 1018, 1019, 1020, 1021, 1022, 1023, 1024, 1025, 1026, 1027, 1028, 1029, 1030, 1031, 1032, 1033, 1034, 1035, 1036, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026, 2027, 2028, 2029, 2030, 3001, 3002, 3003, 3004, 3005, 3006, 3007, 3008, 3009, 3010, 3011, 3012, 3013, 4001, 4002, 4003, 4004, 4005, 4006, 4007, 4008, 4009, 4010, 4011, 4012, 4013, 4014, 4015, 5001, 5002, 5003, 5004, 5005, 5006, 5007, 5008, 5009, 5010, 5011, 5012, 5013, 5014, 5015, 5016, 5017, 5018, 5019, 5020, 5021, 5022, 5023, 5024, 5025, 5026, 5027, 5028, 5029, 5030, 5031, 5032, 5033, 5034, 5035, 5036, 5037, 5038, 5039, 5040, 5041, 5042, 5043, 5044, 5045, 5046, 5047, 5048, 5049, 5050, 5051, 5052, 5053, 5054, 5055, 5056, 5057, 5058, 5059, 5060, 5061, 5062, 5063, 5064, 5065, 5066, 5067, 5068, 5069, 5070, 5071, 5072, 5073, 5074, 5075, 5076, 5077, 5078, 5079, 5080, 5081, 5082, 5083, 5084, 5085, 5086, 5087, 5088, 5089, 5090, 5091, 5092, 5093, 5094, 5095, 5096, 5097, 5098, 5099, 5100, 5101, 5102, 5103, 5104, 5105, 5106, 5107, 5108, 5109, 5110, 5111, 5112, 5113, 5114, 5115, 5116, 5117, 5118, 5119, 5120, 5121, 5122, 5123, 6001, 6002, 6003, 6004, 6005, 6006, 6007, 6008, 6009, 6010, 6011, 6012, 6013, 6014, 6015, 6016, 6017, 6018, 6019, 6020, 6021, 6022, 6023, 6024, 6025, 6026, 6027, 6028, 6029, 6030, 6031, 6032, 6033, 6034, 6035, 6036, 6037, 6038, 6039, 6040, 6041, 6042, 6043, 6044, 6045, 6046, 6047, 6048, 6049, 6050, 6051, 6052, 6053, 6054, 6055, 6056, 6057, 6058, 6059, 6060, 6061, 6062, 6063, 6064, 6065, 6066, 6067, 6068, 6069, 6070, 6071, 6072, 6073, 6074, 6075, 6076, 6077, 6078, 6079, 6080, 6081, 6082, 6083, 6084, 6085, 6086, 6087, 6088, 6089, 6090, 6091, 6092, 6093, 6094, 6095, 6096, 6097, 6098, 6099, 6100, 6101, 6102, 6103, 6104, 6105, 6106, 6107, 6108, 6109, 6110, 6111, 6112, 6113, 6114, 6115, 6116, 6117, 6118, 6119, 6120, 6121, 6122, 6123, 6124, 6125, 6126, 6127, 6128, 6129, 6130, 6131, 6132, 6133, 6134, 6135, 6136, 6137, 6138, 6139, 6140, 6141, 6142, 6143, 6144, 6145, 6146, 6147, 6148, 6149, 7001, 7002, 90001, 92024, 93013, 95011, 95028, 95029, 95033, 95037, 95038, 95061, 95089, 95097, 95099, 96011, 96020, 96021, 96025, 96044, 96057, 96058, 96059, 96063, 96079, 96080, 96087, 96089, 96096, 96103, 96116, 97001, 97002, 98001, 106063])
import re as _re
top = []
_seen_names = set()
for _un in sorted(units, key=lambda x: (-x.get("rarity", 0), x["id"])):
    _name = UNIT_NAMES.get(_un["id"])
    if not _name or _un["id"] not in BSP_UNITS or _un["id"] >= 90000:
        continue
    _base = _re.sub(r"\s*\(.*\)$", "", _name).lower()
    if _base in _seen_names:
        continue
    _seen_names.add(_base)
    top.append(_un)
    if len(top) == 5:
        break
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
