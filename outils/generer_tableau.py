# Genere grafana/tableaux/meteo.json : python3 outils/generer_tableau.py grafana/tableaux/meteo.json
import json, sys
DS = {"type": "influxdb", "uid": "meteo-influxdb"}
panels = []
pid = [0]
def q(sql, alias="", ref="A"):
    return {"refId": ref, "datasource": DS, "rawQuery": True, "resultFormat": "time_series", "query": sql, "alias": alias}
RENOMMER = [
    ("^tempinf$", "Intérieur (console)"),
    ("^tempf$", "Extérieur"),
    ("^temp(\\d+)f$", "Canal $1"),
    ("^tf_ch(\\d+)$", "Sonde sol/eau $1"),
]
def ren():
    return [{"id": "renameByRegex", "options": {"regex": r, "renamePattern": p}} for r, p in RENOMMER]
def panel(kind, title, targets, x, y, w, h, unit=None, extra=None, transforms=None, decimals=None):
    pid[0] += 1
    p = {"id": pid[0], "type": kind, "title": title, "datasource": DS, "targets": targets,
         "gridPos": {"x": x, "y": y, "w": w, "h": h},
         "fieldConfig": {"defaults": {}, "overrides": []}, "options": {}}
    if unit: p["fieldConfig"]["defaults"]["unit"] = unit
    if decimals is not None: p["fieldConfig"]["defaults"]["decimals"] = decimals
    if transforms: p["transformations"] = transforms
    if kind == "timeseries":
        p["fieldConfig"]["defaults"]["custom"] = {"lineWidth": 1, "fillOpacity": 0, "spanNulls": 3600000, "showPoints": "never"}
        p["options"] = {"legend": {"displayMode": "table", "placement": "bottom", "calcs": ["min", "max", "mean", "lastNotNull"]},
                        "tooltip": {"mode": "multi", "sort": "desc"}}
    if kind == "stat":
        p["options"] = {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                        "colorMode": "none", "graphMode": "area", "textMode": "value_and_name", "justifyMode": "auto"}
    if extra:
        for k, v in extra.items():
            if k == "custom": p["fieldConfig"]["defaults"]["custom"].update(v)
            else: p[k] = v
    panels.append(p)
    return p
def row(title, y):
    pid[0] += 1
    panels.append({"id": pid[0], "type": "row", "title": title, "collapsed": False, "gridPos": {"x": 0, "y": y, "w": 24, "h": 1}, "panels": []})

# Ligne 1 : valeurs actuelles
row("Maintenant", 0)
panel("stat", "Températures", [q('SELECT last("temperature_c") FROM "temperature" WHERE $timeFilter GROUP BY "canal"', "$tag_canal")], 0, 1, 8, 5, "celsius", transforms=ren(), decimals=1)
panel("stat", "Étages", [q('SELECT last("temperature_c") AS "t", last("humidite_pct") AS "h" FROM "etage" WHERE "etage" =~ /^[0-9]+$/ AND $timeFilter GROUP BY "etage"', "Étage $tag_etage $col")], 8, 1, 6, 5, decimals=1,
      extra={"fieldConfig": {"defaults": {"decimals": 1}, "overrides": [
          {"matcher": {"id": "byRegexp", "options": ".* temp\\.$"}, "properties": [{"id": "unit", "value": "celsius"}]},
          {"matcher": {"id": "byRegexp", "options": ".* humid\\.$"}, "properties": [{"id": "unit", "value": "percent"}]}]}},
      transforms=[{"id": "renameByRegex", "options": {"regex": "^(Étage \\d+) t$", "renamePattern": "$1 temp."}},
                  {"id": "renameByRegex", "options": {"regex": "^(Étage \\d+) h$", "renamePattern": "$1 humid."}}])
panel("stat", "Humidité extérieure", [q('SELECT last("humidite_pct") FROM "etage" WHERE "etage" = \'exterieur\' AND $timeFilter', "Extérieur")], 14, 1, 3, 5, "percent", decimals=0)
panel("stat", "Pluie aujourd'hui", [q('SELECT last("journalier_mm") FROM "pluie" WHERE $timeFilter', "Jour")], 17, 1, 3, 5, "suffix: mm", decimals=1)
panel("stat", "Pression relative", [q('SELECT last("pression_relative_hpa") FROM "meteo" WHERE $timeFilter', "Pression")], 20, 1, 4, 5, "pressurehpa", decimals=1)

row("Évolution", 6)
panel("timeseries", "Températures", [q('SELECT mean("temperature_c") FROM "temperature" WHERE $timeFilter GROUP BY time($__interval), "canal" fill(null)', "$tag_canal")], 0, 7, 24, 9, "celsius", transforms=ren(), decimals=1)
panel("timeseries", "Humidité (extérieur et étages)", [q('SELECT mean("humidite_pct") FROM "etage" WHERE $timeFilter GROUP BY time($__interval), "etage" fill(null)', "Étage $tag_etage")], 0, 16, 12, 8, "percent", decimals=0,
      transforms=[{"id": "renameByRegex", "options": {"regex": "^Étage exterieur$", "renamePattern": "Extérieur"}}])
panel("timeseries", "Pression atmosphérique (relative, ramenée au niveau de la mer)", [q('SELECT mean("pression_relative_hpa") FROM "meteo" WHERE $timeFilter GROUP BY time($__interval) fill(null)', "Relative")], 12, 16, 12, 8, "pressurehpa", decimals=1)
panel("timeseries", "Pluie : intensité", [q('SELECT max("intensite_mm_h") FROM "pluie" WHERE $timeFilter GROUP BY time($__interval) fill(null)', "Intensité")], 0, 24, 12, 8, "mm/h",
      extra={"custom": {"drawStyle": "bars", "fillOpacity": 60}})
panels[-1]["fieldConfig"]["defaults"]["min"] = 0
panel("timeseries", "Rayonnement solaire", [q('SELECT mean("rayonnement_solaire_w_m2") FROM "meteo" WHERE $timeFilter GROUP BY time($__interval) fill(null)', "Rayonnement")], 12, 24, 12, 8, "W/m²")
panels[-1]["fieldConfig"]["defaults"]["min"] = 0
panel("timeseries", "CO₂", [q('SELECT mean("co2_ppm") FROM "meteo" WHERE $timeFilter GROUP BY time($__interval) fill(null)', "CO₂")], 0, 32, 24, 8, "ppm",
      extra={"fieldConfig": {"defaults": {"unit": "ppm", "custom": {"lineWidth": 1, "spanNulls": 3600000, "showPoints": "never"},
             "thresholds": {"mode": "absolute", "steps": [{"color": "green", "value": None}, {"color": "orange", "value": 1000}, {"color": "red", "value": 1500}]}},
             "overrides": []}})
panels[-1]["fieldConfig"]["defaults"]["custom"]["thresholdsStyle"] = {"mode": "line"}

row("Synthèses journalières (fuseau Europe/Paris)", 40)
TZ = " tz('Europe/Paris')"
panel("timeseries", "Températures extérieures : minimum et maximum par jour",
      [q('SELECT min("temperature_c") AS "Minimum", max("temperature_c") AS "Maximum", mean("temperature_c") AS "Moyenne" FROM "temperature" WHERE "canal" = \'tempf\' AND $timeFilter GROUP BY time(1d) fill(none)' + TZ, "$col")],
      0, 41, 12, 9, "celsius", decimals=1, extra={"custom": {"showPoints": "always", "spanNulls": False}})
panels[-1]["fieldConfig"]["overrides"] = [
    {"matcher": {"id": "byName", "options": n}, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": c}}]}
    for n, c in (("Minimum", "blue"), ("Maximum", "red"), ("Moyenne", "green"))]
panel("timeseries", "Cumul de pluie par jour",
      [q('SELECT max("journalier_mm") FROM "pluie" WHERE $timeFilter GROUP BY time(1d) fill(none)' + TZ, "Pluie du jour")],
      12, 41, 12, 9, "suffix: mm", decimals=1, extra={"custom": {"drawStyle": "bars", "fillOpacity": 70, "spanNulls": False}})
panels[-1]["fieldConfig"]["defaults"]["min"] = 0
panel("stat", "Cumul de pluie sur la période",
      [q('SELECT sum("jour") FROM (SELECT max("journalier_mm") AS "jour" FROM "pluie" WHERE $timeFilter GROUP BY time(1d)' + TZ + ')', "Période")],
      0, 50, 6, 4, "suffix: mm", decimals=1)
panel("stat", "Température extérieure : extrêmes de la période",
      [q('SELECT min("temperature_c") AS "Minimum", max("temperature_c") AS "Maximum" FROM "temperature" WHERE "canal" = \'tempf\' AND $timeFilter', "$col")],
      6, 50, 18, 4, "celsius", decimals=1)

d = {"uid": "meteo-ecowitt", "title": "Station météo Ecowitt", "tags": ["meteo"], "timezone": "Europe/Paris",
     "editable": False, "graphTooltip": 1, "refresh": "1m", "schemaVersion": 39, "version": 1,
     "time": {"from": "now-7d", "to": "now"},
     "timepicker": {"refresh_intervals": ["1m", "5m", "15m", "1h"]},
     "panels": panels, "templating": {"list": []}, "annotations": {"list": []}}
json.dump(d, open(sys.argv[1], "w"), ensure_ascii=False, indent=2)
