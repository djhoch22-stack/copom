/* COPom — Colorado boys and girls basketball, baseball and softball ratings. No build step; plain JS.
   Girls pages live under /girls, baseball under /baseball and softball under /softball (same app, data from /data/<name>/).
   BB is true for both baseball and softball, which share their pages; SB marks what only softball does differently.
   Past seasons add the season to the address: /2025-26/, /girls/2025-26/ (data from /data/<name>/<season>/). */
(function () {
  "use strict";
  var D, T = {}, byRank = [], main = document.getElementById("main");
  var GIRLS = /^\/girls(\/|$)/.test(location.pathname), SB = /^\/softball(\/|$)/.test(location.pathname), BB = SB || /^\/baseball(\/|$)/.test(location.pathname);
  var SITE = SB ? "COPom Softball" : BB ? "COPom Baseball" : GIRLS ? "COPom Girls" : "COPom";
  var SECT = SB ? "softball" : BB ? "baseball" : GIRLS ? "girls" : "boys";
  // newest first; the first one is the section's home. Add a season here once its data folder exists.
  var SEASONS = { boys: ["2026-27", "2025-26", "2024-25", "2023-24", "2022-23", "2021-22"], girls: ["2026-27", "2025-26", "2024-25", "2023-24", "2022-23", "2021-22"],
    baseball: ["2025-26", "2024-25", "2023-24", "2022-23", "2021-22"], softball: ["2026-27", "2025-26", "2024-25", "2023-24", "2022-23", "2021-22"] };
  var LIVE = SB ? "2027-28" : "2026-27", BASEBALL_OPENS = "2026-12-25", FIRST_GAMES = "2027-03-06";  // the live season's data sits in the section's main folder; finished ones in <season>/. Softball is a fall sport: 2026-27 is fall 2026, already finished. FIRST_GAMES: CHSAA's first baseball contest date
  if (iso(new Date()) >= BASEBALL_OPENS) SEASONS.baseball.unshift(LIVE);          // until then /baseball/ shows the last finished season
  var asked = (location.pathname.match(/\/(\d{4}-\d{2})(\/|$)/) || [])[1];
  var PAST = SEASONS[SECT].indexOf(asked) > 0 ? asked : "";      // an archived season is showing
  var CLASSES = SB ? ["5A", "4A", "3A"] : ["6A", "5A", "4A", "3A", "2A", "1A"].slice(BB || PAST === "2021-22" ? 1 : 0);   // basketball added 6A in 2022-23
  function base(sect, season) { return (sect === "boys" ? "" : "/" + sect) + (SEASONS[sect].indexOf(season) > 0 ? "/" + season : ""); }
  function seasonLabel(sect, s) { return sect === "softball" ? s.slice(0, 4) : sect === "baseball" ? "20" + s.slice(5) : s.replace("-", "–"); }   // baseball is a spring sport (2025-26 = 2026), softball a fall one (2025-26 = 2025)
  var P = base(SECT, PAST);                            // URL prefix for this section's pages
  var SHOWN = PAST || SEASONS[SECT][0], DATA = "/data" + base(SECT, "") + (SHOWN === LIVE ? "" : "/" + SHOWN) + "/";
  var SPORT = SB ? "softball" : BB ? "baseball" : "basketball", LABEL = BB ? "Varsity " + SPORT : (GIRLS ? "Girls" : "Boys") + " varsity basketball";
  var UNITS = BB ? "runs" : "points", SITEWORD = BB ? "field" : "floor";
  var RUNRULE = SB ? "15 runs after 3 innings, 12 after 4 or 10 after 5" : "20 runs after 3 innings, 15 after 4 or 10 after 5";
  function season() { return seasonLabel(SECT, D.meta.season); }
  function done() { return (BB || PAST) && !D.games.some(function (g) { return g.st === "S"; }); }              // season finished
  function wl(t) { return t.w + "–" + t.l + (t.tie ? "–" + t.tie : ""); }

  // ---------- helpers ----------
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function q() { return new URLSearchParams(location.search); }
  function sgn(x, d) { if (x == null) return "—"; var s = x.toFixed(d == null ? 1 : d); return x > 0 ? "+" + s : s; }
  function f1(x) { return x == null ? "—" : x.toFixed(1); }
  function pct(p) { return Math.round(p * 100) + "%"; }
  function emCls(x) { return x > 0 ? "pos" : x < 0 ? "neg" : ""; }
  function parseDate(s) { var p = s.split("-"); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function iso(d) { return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); }
  function fmtDate(s, long) {
    var d = parseDate(s);
    return d.toLocaleDateString("en-US", long ? { weekday: "long", month: "long", day: "numeric", year: "numeric" } : { weekday: "short", month: "short", day: "numeric" });
  }
  function logo(t, cls) {
    return t && t.mascot ? '<img class="logo ' + (cls || "") + '" loading="lazy" alt="" src="' + esc(t.mascot) + '?width=64&height=64&fit=bounds">' : '<span class="logo ph ' + (cls || "") + '"></span>';
  }
  // State champions by section and season (from CHSAA's championship recaps). Add each new season's winners here.
  var CHAMPS = {
    "softball/2026-27": [
      "e7b8ecd0-c030-4884-a63a-4fe4ff55b783",  // 5A Broomfield
      "abc06c1a-757c-4e63-8271-7f6698536ebd",  // 4A Windsor
      "fe288624-de4e-4378-96d2-7dec49472efa"  // 3A Lyons
    ],
    "softball/2025-26": [
      "e7b8ecd0-c030-4884-a63a-4fe4ff55b783",  // 5A Broomfield
      "fbf54026-b6cc-41c1-ab0d-fb58d237846a",  // 4A Holy Family
      "58070c0a-5c1d-4ba2-b64f-24a97dab3e4b"  // 3A University
    ],
    "softball/2024-25": [
      "beda9b76-2528-4fe5-9232-71f6fbc07cdb",  // 5A Riverdale Ridge
      "240db584-e76c-4398-85bd-6b3301ce194e",  // 4A Lutheran
      "a7dc1163-695f-4a68-8049-ef8bd630c21b"  // 3A Eaton
    ],
    "softball/2023-24": [
      "2827c0df-5e4f-477c-89d1-aa83ebae3fb1",  // 5A Chatfield
      "240db584-e76c-4398-85bd-6b3301ce194e",  // 4A Lutheran
      "a7dc1163-695f-4a68-8049-ef8bd630c21b"  // 3A Eaton
    ],
    "softball/2022-23": [
      "88c3c3b5-826c-4d83-9ea7-7e41d69dd2f1",  // 5A Columbine
      "240db584-e76c-4398-85bd-6b3301ce194e",  // 4A Lutheran
      "a7dc1163-695f-4a68-8049-ef8bd630c21b"  // 3A Eaton
    ],
    "softball/2021-22": [
      "2c26ccdf-2d85-4f23-bab9-990a68677be8",  // 5A Legend
      "fbf54026-b6cc-41c1-ab0d-fb58d237846a",  // 4A Holy Family
      "240db584-e76c-4398-85bd-6b3301ce194e"  // 3A Lutheran
    ],
    "boys/2023-24": [
      "84cca0c4-525c-4db8-bf1f-e1647ab540c2",  // 6A Valor Christian
      "aa443f5a-ca25-46c2-add4-3cb6c6401da1",  // 5A Mesa Ridge
      "b3232d85-f465-460f-b28e-ebfd555a013b",  // 4A Resurrection Christian
      "b319bf22-54d9-464c-b756-f622e68000e9",  // 3A Yuma
      "f65a891f-44c2-4e99-9cbe-38ba58674134",  // 2A Limon
      "8366109f-c3a4-48fc-95f6-b7ac13682546"  // 1A Cheyenne Wells
    ],
    "boys/2022-23": [
      "878bc1cc-004f-4ed9-9567-5bb085757c5a",  // 6A Denver East
      "aa443f5a-ca25-46c2-add4-3cb6c6401da1",  // 5A Mesa Ridge
      "fbf54026-b6cc-41c1-ab0d-fb58d237846a",  // 4A Holy Family
      "d2f9099d-71dc-4d11-a6f9-51ae89924180",  // 3A Forge Christian
      "0ce47956-eefe-4f66-8cac-5c00d95a1de6",  // 2A Wray
      "160b93d8-0bf3-4cf4-99e2-32454b03eafb"  // 1A Denver Jewish Day
    ],
    "boys/2021-22": [
      "19352a72-40e8-4e3a-af09-28808cee6f3f",  // 5A ThunderRidge
      "da845d5b-320e-4978-8b3c-328564747420",  // 4A Lewis-Palmer
      "50ae4f98-6f32-4a0c-984c-9048782fd06a",  // 3A Aspen
      "b319bf22-54d9-464c-b756-f622e68000e9",  // 2A Yuma
      "7dc6b963-65d2-44a8-aab7-ae6030bbd594"  // 1A McClave
    ],
    "girls/2023-24": [
      "84cca0c4-525c-4db8-bf1f-e1647ab540c2",  // 6A Valor Christian
      "71023e82-34bd-4184-b587-fbebfe64ed2f",  // 5A Roosevelt
      "beda9b76-2528-4fe5-9232-71f6fbc07cdb",  // 4A Riverdale Ridge
      "129ee3dd-eb92-4ccc-9090-935f79349349",  // 3A Colorado Springs Christian
      "f3e3af9b-7d82-4bb1-95a6-05118a0d2442",  // 2A Merino
      "e60114a8-dadb-4ba9-b3ee-c2bf4c8b6e30"  // 1A Briggsdale
    ],
    "girls/2022-23": [
      "a3eb53d8-f32e-46c9-b0fb-cbc2630bba2d",  // 6A Grandview
      "71023e82-34bd-4184-b587-fbebfe64ed2f",  // 5A Roosevelt
      "fbf54026-b6cc-41c1-ab0d-fb58d237846a",  // 4A Holy Family
      "129ee3dd-eb92-4ccc-9090-935f79349349",  // 3A Colorado Springs Christian
      "15008d05-c55e-4b9a-837d-93733ee4036a",  // 2A Sedgwick County
      "e60114a8-dadb-4ba9-b3ee-c2bf4c8b6e30"  // 1A Briggsdale
    ],
    "girls/2021-22": [
      "a3eb53d8-f32e-46c9-b0fb-cbc2630bba2d",  // 5A Grandview
      "25bae5ad-9d5c-4263-b771-3159c5eb79c3",  // 4A Mullen
      "e71bf117-e972-4d79-a73b-45a33bd2c9c4",  // 3A Platte Valley
      "8ed24c52-d56c-4f00-bb15-de52fe3ac72f",  // 2A Holyoke
      "50bf4dd3-23fd-4224-a5d2-0f210e872884"  // 1A Flatirons Academy
    ],
    "baseball/2023-24": [
      "c5b0553b-97b2-480b-9e86-6c8f591a04f6",  // 5A Cherry Creek
      "fbf54026-b6cc-41c1-ab0d-fb58d237846a",  // 4A Holy Family
      "a7dc1163-695f-4a68-8049-ef8bd630c21b",  // 3A Eaton
      "e3e39402-889b-48ae-8d52-8dfe48d07e7c",  // 2A Denver Christian
      "f3e3af9b-7d82-4bb1-95a6-05118a0d2442"  // 1A Merino
    ],
    "boys/2024-25": [
      "d63c2c97-a95a-43eb-9516-4eabaa7c67b0",  // 6A Eaglecrest
      "abc06c1a-757c-4e63-8271-7f6698536ebd",  // 5A Windsor
      "aaa035d1-2aca-477c-8b67-2bf63aa1307c",  // 4A Kent Denver
      "b3232d85-f465-460f-b28e-ebfd555a013b",  // 3A Resurrection Christian
      "fc61d1ec-fc03-4746-bf15-5ee97266f252",  // 2A Simla
      "7dc6b963-65d2-44a8-aab7-ae6030bbd594"   // 1A McClave
    ],
    "girls/2024-25": [
      "a3eb53d8-f32e-46c9-b0fb-cbc2630bba2d",  // 6A Grandview
      "25bae5ad-9d5c-4263-b771-3159c5eb79c3",  // 5A Mullen
      "58070c0a-5c1d-4ba2-b64f-24a97dab3e4b",  // 4A University
      "b3232d85-f465-460f-b28e-ebfd555a013b",  // 3A Resurrection Christian
      "f3e3af9b-7d82-4bb1-95a6-05118a0d2442",  // 2A Merino
      "7dc6b963-65d2-44a8-aab7-ae6030bbd594"   // 1A McClave
    ],
    "boys/2025-26": [
      "a7746bd4-9a72-47f0-bd1c-8eaecd0ede9e",  // 6A Rock Canyon
      "240db584-e76c-4398-85bd-6b3301ce194e",  // 5A Lutheran
      "aaa035d1-2aca-477c-8b67-2bf63aa1307c",  // 4A Kent Denver
      "1ee87b1e-5f95-4c75-93b2-bf2d4da1123b",  // 3A Strasburg
      "fc61d1ec-fc03-4746-bf15-5ee97266f252",  // 2A Simla
      "7dc6b963-65d2-44a8-aab7-ae6030bbd594"   // 1A McClave
    ],
    "girls/2025-26": [
      "a7da089f-993f-4fe0-876a-1d2e4d4d139b",  // 6A Highlands Ranch
      "240db584-e76c-4398-85bd-6b3301ce194e",  // 5A Lutheran
      "fbf54026-b6cc-41c1-ab0d-fb58d237846a",  // 4A Holy Family
      "df36804f-8506-4b62-92cc-9a758f3359f6",  // 3A Salida
      "fc61d1ec-fc03-4746-bf15-5ee97266f252",  // 2A Simla
      "7dc6b963-65d2-44a8-aab7-ae6030bbd594"   // 1A McClave
    ],
    "baseball/2025-26": [
      "b45846c2-dd22-46b4-b1d9-0d30642bb469",  // 5A Regis Jesuit
      "4a52a63c-4370-4a3f-9d6b-d366133e1856",  // 4A Pueblo County
      "58070c0a-5c1d-4ba2-b64f-24a97dab3e4b",  // 3A University
      "d2f9099d-71dc-4d11-a6f9-51ae89924180",  // 2A Forge Christian
      "50bf4dd3-23fd-4224-a5d2-0f210e872884"   // 1A Flatirons Academy
    ],
    "baseball/2024-25": [
      "c5b0553b-97b2-480b-9e86-6c8f591a04f6",
      "e6c8617b-2d7b-49ea-8083-5f7c92f27c8b",
      "361e978c-7308-4786-bc31-6d1b5102cc1b",
      "d2f9099d-71dc-4d11-a6f9-51ae89924180",
      "0cd0a830-fa27-4319-a234-f044e298526e"
    ],
    "baseball/2022-23": [
      "84cca0c4-525c-4db8-bf1f-e1647ab540c2",
      "7c49b7e0-0e59-47db-ba29-127d1676aa25",
      "a7dc1163-695f-4a68-8049-ef8bd630c21b",
      "e3e39402-889b-48ae-8d52-8dfe48d07e7c",
      "140b4d76-5705-4404-874b-285e01cda680"
    ],
    "baseball/2021-22": [
      "e7b8ecd0-c030-4884-a63a-4fe4ff55b783",
      "b546dc91-9e87-490c-888f-53ffb790475e",
      "a7dc1163-695f-4a68-8049-ef8bd630c21b",
      "f65a891f-44c2-4e99-9cbe-38ba58674134",
      "f3e3af9b-7d82-4bb1-95a6-05118a0d2442"
    ]
  };
  // State runners-up (silver trophy), same layout.
  var RUNNERS = {
    "softball/2026-27": [
      "240db584-e76c-4398-85bd-6b3301ce194e",  // 5A Lutheran
      "fbf54026-b6cc-41c1-ab0d-fb58d237846a",  // 4A Holy Family
      "0efc3aac-4b5a-49c4-a219-c7aa78250d14"  // 3A D'Evelyn
    ],
    "softball/2025-26": [
      "2c26ccdf-2d85-4f23-bab9-990a68677be8",  // 5A Legend
      "abc06c1a-757c-4e63-8271-7f6698536ebd",  // 4A Windsor
      "a7dc1163-695f-4a68-8049-ef8bd630c21b"  // 3A Eaton
    ],
    "softball/2024-25": [
      "9f3f1334-5695-4e1c-af1e-03126b42803f",  // 5A Cherokee Trail
      "abc06c1a-757c-4e63-8271-7f6698536ebd",  // 4A Windsor
      "58070c0a-5c1d-4ba2-b64f-24a97dab3e4b"  // 3A University
    ],
    "softball/2023-24": [
      "5d00dc90-6f67-49ba-8387-18796f500fa8",  // 5A Erie
      "beda9b76-2528-4fe5-9232-71f6fbc07cdb",  // 4A Riverdale Ridge
      "c5e7c30d-ed08-4786-91b7-86fbf05ff98c"  // 3A Thomas Jefferson
    ],
    "softball/2022-23": [
      "b6de05c7-7213-4ae0-85c8-a021192bd3c0",  // 5A Douglas County
      "fbf54026-b6cc-41c1-ab0d-fb58d237846a",  // 4A Holy Family
      "58070c0a-5c1d-4ba2-b64f-24a97dab3e4b"  // 3A University
    ],
    "softball/2021-22": [
      "88c3c3b5-826c-4d83-9ea7-7e41d69dd2f1",  // 5A Columbine
      "0efc3aac-4b5a-49c4-a219-c7aa78250d14",  // 4A D'Evelyn
      "58070c0a-5c1d-4ba2-b64f-24a97dab3e4b"  // 3A University
    ],
    "boys/2023-24": [
      "19352a72-40e8-4e3a-af09-28808cee6f3f",  // 6A ThunderRidge
      "abc06c1a-757c-4e63-8271-7f6698536ebd",  // 5A Windsor
      "aaa035d1-2aca-477c-8b67-2bf63aa1307c",  // 4A Kent Denver
      "60072bf0-cdce-4dd5-a5b4-7f3be9b6cc74",  // 3A The Vanguard School
      "3bfdca67-f23c-44c3-96f6-5726e6aef8bd",  // 2A Sanford
      "7dc6b963-65d2-44a8-aab7-ae6030bbd594"  // 1A McClave
    ],
    "boys/2022-23": [
      "e2419c43-4738-442a-8ce7-faaa242be730",  // 6A Fossil Ridge
      "f22e9ad9-f68e-4aeb-ad0f-d13814cb080d",  // 5A Air Academy
      "b3232d85-f465-460f-b28e-ebfd555a013b",  // 4A Resurrection Christian
      "df36804f-8506-4b62-92cc-9a758f3359f6",  // 3A Salida
      "3bfdca67-f23c-44c3-96f6-5726e6aef8bd",  // 2A Sanford
      "db4e8a5e-955a-460e-b27f-dbdc2ec70716"  // 1A Belleview Christian
    ],
    "boys/2021-22": [
      "e2419c43-4738-442a-8ce7-faaa242be730",  // 5A Fossil Ridge
      "2db357ed-5384-4f2c-8cdc-0c45323859a7",  // 4A Pueblo South
      "02a93e15-75ea-44a1-b17c-c8108d19497a",  // 3A Centauri
      "3bfdca67-f23c-44c3-96f6-5726e6aef8bd",  // 2A Sanford
      "f3e3af9b-7d82-4bb1-95a6-05118a0d2442"  // 1A Merino
    ],
    "girls/2023-24": [
      "b45846c2-dd22-46b4-b1d9-0d30642bb469",  // 6A Regis Jesuit
      "5692308f-6390-46e8-aea4-7ed60acd84b1",  // 5A Northfield
      "fbf54026-b6cc-41c1-ab0d-fb58d237846a",  // 4A Holy Family
      "661376da-185b-4f38-91c0-e159277b146d",  // 3A Peyton
      "6ea529bd-efc2-4bf1-bc84-6a18d165cb78",  // 2A Burlington
      "8c11b87c-d7e2-41da-9d18-dda7d955874b"  // 1A Stratton
    ],
    "girls/2022-23": [
      "26836240-7aaa-4b29-9547-7aa9f546e388",  // 6A Monarch
      "abc06c1a-757c-4e63-8271-7f6698536ebd",  // 5A Windsor
      "0efc3aac-4b5a-49c4-a219-c7aa78250d14",  // 4A D'Evelyn
      "60072bf0-cdce-4dd5-a5b4-7f3be9b6cc74",  // 3A The Vanguard School
      "f3e3af9b-7d82-4bb1-95a6-05118a0d2442",  // 2A Merino
      "7dc6b963-65d2-44a8-aab7-ae6030bbd594"  // 1A McClave
    ],
    "girls/2021-22": [
      "84cca0c4-525c-4db8-bf1f-e1647ab540c2",  // 5A Valor Christian
      "abc06c1a-757c-4e63-8271-7f6698536ebd",  // 4A Windsor
      "58070c0a-5c1d-4ba2-b64f-24a97dab3e4b",  // 3A University
      "3bfdca67-f23c-44c3-96f6-5726e6aef8bd",  // 2A Sanford
      "e60114a8-dadb-4ba9-b3ee-c2bf4c8b6e30"  // 1A Briggsdale
    ],
    "baseball/2023-24": [
      "b45846c2-dd22-46b4-b1d9-0d30642bb469",  // 5A Regis Jesuit
      "4a52a63c-4370-4a3f-9d6b-d366133e1856",  // 4A Pueblo County
      "58070c0a-5c1d-4ba2-b64f-24a97dab3e4b",  // 3A University
      "f65a891f-44c2-4e99-9cbe-38ba58674134",  // 2A Limon
      "0cd0a830-fa27-4319-a234-f044e298526e"  // 1A Akron
    ],
    "boys/2025-26": [
      "9c2ddb14-73fb-4d93-a72a-edafd7305932",  // 6A Ralston Valley
      "58d3f76e-6759-44d4-81b6-618acf95086c",  // 5A Silver Creek
      "58070c0a-5c1d-4ba2-b64f-24a97dab3e4b",  // 4A University
      "d2f9099d-71dc-4d11-a6f9-51ae89924180",  // 3A Forge Christian
      "f65a891f-44c2-4e99-9cbe-38ba58674134",  // 2A Limon
      "8366109f-c3a4-48fc-95f6-b7ac13682546"   // 1A Cheyenne Wells
    ],
    "boys/2024-25": [
      "84cca0c4-525c-4db8-bf1f-e1647ab540c2",  // 6A Valor Christian
      "45abcf6b-c2a7-4506-807c-bf4c91571571",  // 5A Green Mountain
      "39d045c4-e9d3-4481-9dcb-de5bf3e30eb1",  // 4A Colorado Academy
      "1ee87b1e-5f95-4c75-93b2-bf2d4da1123b",  // 3A Strasburg
      "e4554552-3a57-43cd-ba07-809c58d05e3f",  // 2A Crowley County
      "50bf4dd3-23fd-4224-a5d2-0f210e872884"   // 1A Flatirons Academy
    ],
    "girls/2025-26": [
      "5692308f-6390-46e8-aea4-7ed60acd84b1",  // 6A Northfield
      "45abcf6b-c2a7-4506-807c-bf4c91571571",  // 5A Green Mountain
      "aaa035d1-2aca-477c-8b67-2bf63aa1307c",  // 4A Kent Denver
      "b319bf22-54d9-464c-b756-f622e68000e9",  // 3A Yuma
      "f3e3af9b-7d82-4bb1-95a6-05118a0d2442",  // 2A Merino
      "f1576c33-7ec2-472c-9f3f-350e260f9a29"   // 1A Flagler
    ],
    "girls/2024-25": [
      "2c26ccdf-2d85-4f23-bab9-990a68677be8",  // 6A Legend
      "f22e9ad9-f68e-4aeb-ad0f-d13814cb080d",  // 5A Air Academy
      "821b5e42-b848-4d97-a193-ca8eea4873c0",  // 4A Delta
      "e3e39402-889b-48ae-8d52-8dfe48d07e7c",  // 3A Denver Christian
      "15008d05-c55e-4b9a-837d-93733ee4036a",  // 2A Sedgwick County
      "3f9ae016-01e0-46ad-9cbc-9fa56908f3b9"   // 1A Idalia
    ],
    "baseball/2025-26": [
      "e9a1a770-a960-4dc8-a602-30a6844b9e19",  // 5A Arvada West
      "c74faed9-428d-42ef-ba10-5b1586e37620",  // 4A Falcon
      "0efc3aac-4b5a-49c4-a219-c7aa78250d14",  // 3A D'Evelyn
      "aff0ae97-7ab5-4326-8018-dc21cfcc7d38",  // 2A Monte Vista
      "0cd0a830-fa27-4319-a234-f044e298526e"   // 1A Akron
    ],
    "baseball/2024-25": [
      "b45846c2-dd22-46b4-b1d9-0d30642bb469",  // 5A Regis Jesuit
      "983a699f-d569-4ca2-a82b-26ea72197bb8",  // 4A Cheyenne Mountain
      "58070c0a-5c1d-4ba2-b64f-24a97dab3e4b",  // 3A University
      "e3e39402-889b-48ae-8d52-8dfe48d07e7c",  // 2A Denver Christian
      "50bf4dd3-23fd-4224-a5d2-0f210e872884"   // 1A Flatirons Academy
    ],
    "baseball/2022-23": [
      "9f3f1334-5695-4e1c-af1e-03126b42803f",  // 5A Cherokee Trail
      "e6c8617b-2d7b-49ea-8083-5f7c92f27c8b",  // 4A Golden
      "58070c0a-5c1d-4ba2-b64f-24a97dab3e4b",  // 3A University
      "f65a891f-44c2-4e99-9cbe-38ba58674134",  // 2A Limon
      "50bf4dd3-23fd-4224-a5d2-0f210e872884"   // 1A Flatirons Academy
    ],
    "baseball/2021-22": [
      "49540692-4da9-4a2e-8d54-d80628ac50c5",  // 5A Legacy
      "983a699f-d569-4ca2-a82b-26ea72197bb8",  // 4A Cheyenne Mountain
      "58070c0a-5c1d-4ba2-b64f-24a97dab3e4b",  // 3A University
      "2032d409-e130-4e24-9c6a-0119c963273c",  // 2A St. Mary's
      "402e30c8-eb1c-483f-a852-e87a55d4175f"   // 1A Holly
    ]
  };
  function finish(id) {                    // "2026 5A state champion" / "... state runner-up", or "" for everyone else
    var k = SECT + "/" + D.meta.season, won = (CHAMPS[k] || []).indexOf(id) >= 0;
    return won || (RUNNERS[k] || []).indexOf(id) >= 0 ? "20" + D.meta.season.slice(5) + " " + T[id].cls + " state " + (won ? "champion" : "runner-up") : "";
  }
  function champ(id) {                     // gold trophy after a state champion's name, silver after the runner-up's
    var tip = finish(id);
    if (!tip) return "";
    return ' <span class="champ' + (/champion$/.test(tip) ? "" : " second") + '" role="img" aria-label="' + tip + '" title="' + tip + '">🏆</span>';
  }
  function teamLink(id, name) {
    return id && T[id] ? '<a href="' + P + '/?team=' + id + '" data-nav>' + esc(T[id].name) + "</a>" + champ(id) : esc(name);
  }
  function fade() { var pr = D.meta.params; return pr ? Math.round(pr.prior_fade) : 8; }
  function prov(t) { return t.n < D.meta.minGames; }
  function go(url) { history.pushState(null, "", url); route(); if (!location.hash) window.scrollTo(0, 0); }
  function setTitle(s) { document.title = s ? s + " · " + SITE : SITE + " · Colorado " + SPORT + " ratings"; }

  document.addEventListener("click", function (e) {
    var a = e.target.closest("a");
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey || a.target || a.hasAttribute("data-reload")) return;
    var href = a.getAttribute("href");
    if (href && href.charAt(0) === "/" && href.indexOf("//") !== 0 && !/\.(json|css|js)$/.test(href)) { e.preventDefault(); go(href); }
  });
  window.addEventListener("popstate", route);

  // Projection for any pair, mirrors scripts/model.py project()
  function ncdf(z) { // Abramowitz-Stegun erf
    var t = 1 / (1 + 0.3275911 * Math.abs(z) / Math.SQRT2);
    var y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-z * z / 2);
    return 0.5 * (1 + (z >= 0 ? y : -y));
  }
  function toRuns(x) { var m = D.meta; x = Math.max(x, 0); return (x * x + m.runV) / (m.runK * m.runK) - m.runC; }   // mirrors core.to_runs
  // he / ae: runs taken off the other team by the home / away starting pitcher; hl / al: runs added by a lineup change (baseball, square-root run scale)
  function project(hid, aid, neutral, he, ae, hl, al) {
    var m = D.meta, hc = neutral ? 0 : m.hca;
    var hp = m.mu + m.O[hid] - m.D[aid] + hc / 2, ap = m.mu + m.O[aid] - m.D[hid] - hc / 2;
    if (m.eff) { var poss = m.t0 + m.T[hid] + m.T[aid]; hp *= poss / 100; ap *= poss / 100; }
    if (m.totalShrink != null) { var tot = m.avgTotal + m.totalShrink * (hp + ap - m.avgTotal), mar = hp - ap; hp = (tot + mar) / 2; ap = (tot - mar) / 2; }
    hp += (hl || 0) - (ae || 0); ap += (al || 0) - (he || 0);
    var margin = hp - ap, p = ncdf(margin / m.sigma);
    if (BB) { hp = toRuns(hp); ap = toRuns(ap); margin = hp - ap; }
    var hs = Math.round(hp), as = Math.round(ap);
    if (hs === as) { if (margin >= 0) hs++; else as++; }
    var out = { hs: hs, as: as, hp: p, m: margin };
    if (m.rr) out.rr = 1 / (1 + Math.exp(-(m.rr[0] + m.rr[1] * Math.abs(margin) + m.rr[2] * (hp + ap))));   // run-rule finish: 10+ runs apart
    return out;
  }

  // ---------- tooltips (hover on desktop, tap on phones) ----------
  var TIPS = {
    em: "Net Rating (adjusted efficiency margin): how many points this team would beat an average Colorado team by on a neutral floor, after adjusting for opponent strength. 0 = average, +20 = good, top teams +45 or more. The gap between two teams' NetRtg ≈ the expected margin between them.",
    o: "Offensive Rating (adjusted): points per game this team would score against an average Colorado defense on a neutral floor. Higher is better.",
    d: "Defensive Rating (adjusted): points per game this team would allow against an average Colorado offense on a neutral floor. Lower is better.",
    sos: "Strength of Schedule: the average NetRtg of the opponents a team has played. Higher = tougher schedule.",
    t: "Adjusted Tempo: possessions per game this team would play against an average-tempo Colorado opponent. Higher = faster. Uses box-score possessions where posted and estimates the rest from final scores.",
    luck: "Luck: actual win rate minus the win rate this team's current ratings expect from the same games. Positive = won more than its play suggests (usually close games going its way). +.100 is about one extra win per 10 games.",
    soso: "Opponents' offense: the average ORtg of the opponents a team has played. Higher = faced better offenses.",
    sosd: "Opponents' defense: the average DRtg of the opponents a team has played. Lower = faced better defenses.",
    ncsos: "NCSOS (non-conference strength of schedule): the average NetRtg of opponents played outside the team's own league (out-of-state opponents included).",
    xw: "Projected final record: wins so far plus the summed win chances of every remaining game against a rated opponent.",
    n: "Rated games played (finals against Colorado or rated out-of-state opponents). Ranks are provisional (P) until a team has 4."
  };
  if (BB) {
    TIPS.em = "Net Rating: how many runs this team would beat an average Colorado team by on a neutral field, after adjusting for opponent strength. 0 = average.";
    TIPS.o = "Offensive Rating (adjusted): runs per game this team would score against an average Colorado team on a neutral field. Higher is better.";
    TIPS.d = "Defensive Rating (adjusted): runs per game this team would allow to an average Colorado team on a neutral field. It covers pitching and fielding together. Lower is better.";
    TIPS.luck = "Luck: actual win rate minus the win rate this team's ratings expect from the same games. Positive = won more than its scores suggest (usually close games going its way).";
  }
  var tipBox = document.createElement("div");
  tipBox.className = "tipbox"; tipBox.setAttribute("role", "tooltip"); tipBox.hidden = true;
  document.body.appendChild(tipBox);
  var tipFor = null;
  function showTip(el) {
    tipFor = el; tipBox.textContent = el.dataset.tip; tipBox.hidden = false;
    var r = el.getBoundingClientRect(), w = Math.min(300, window.innerWidth - 24);
    tipBox.style.width = w + "px";
    tipBox.style.left = Math.max(12, Math.min(r.left + r.width / 2 - w / 2, window.innerWidth - w - 12)) + "px";
    tipBox.style.top = (r.bottom + 8) + "px";
  }
  function hideTip() { tipBox.hidden = true; tipFor = null; }
  document.addEventListener("mouseover", function (e) { var el = e.target.closest && e.target.closest("[data-tip]"); if (el) showTip(el); else if (tipFor && !e.target.closest(".tipbox")) hideTip(); });
  document.addEventListener("click", function (e) {
    var el = e.target.closest && e.target.closest("[data-tip]");
    if (el) { e.stopPropagation(); e.preventDefault(); if (tipFor === el && !tipBox.hidden && e.pointerType !== "mouse") hideTip(); else showTip(el); return; }
    hideTip();
  }, true);
  document.addEventListener("focusin", function (e) { if (e.target.dataset && e.target.dataset.tip) showTip(e.target); });
  document.addEventListener("focusout", hideTip);
  window.addEventListener("scroll", hideTip, { passive: true });

  // Projected final record as whole games: wins rounded, losses = the rest, so the two always add up to the games counted.
  function projWL(t) { var w = Math.round(t.xw); return w + "–" + (Math.round(t.xw + t.xl) - w); }
  // Baseball: until CHSAA's first contest date every team shows its projected record; from that day, its real one.
  function unplayed(t) { return BB && SHOWN === LIVE && iso(new Date()) < FIRST_GAMES && t.xw + t.xl > 0; }
  function recCell(t) { return unplayed(t) ? '<span class="pwl" title="Projected record from the games posted so far">' + projWL(t) + "</span>" : wl(t); }

  // ---------- views ----------
  var R = { cls: "", league: "", qs: "", sort: "rank", dir: 1, page: 0, rankMode: "state" };
  var PAGE = 50;

  function viewRankings() {
    setTitle("");
    var m = D.meta, p = q();
    R.cls = CLASSES.indexOf(p.get("class")) >= 0 ? p.get("class") : R.cls;
    if (p.get("rank") === "class") { R.rankMode = "class"; if (R.sort === "rank") R.sort = "crank"; }
    var leagues = Array.from(new Set(D.teams.map(function (t) { return t.league; }).filter(Boolean))).sort();
    var early = m.teams4 < m.teamsRated * 0.9;
    main.innerHTML =
      '<p class="kicker">' + LABEL + ' · ' + esc(season()) + "</p>" +
      "<h1>Colorado " + (BB ? "" : GIRLS ? "girls " : "boys ") + SPORT + " ratings</h1>" +
      '<p class="sub">Opponent-adjusted team ratings, projections and schedules for every CHSAA school.</p>' +
      '<div class="stat-line"><span><b>' + m.teamsRated + "</b> of " + m.teamsTotal + " teams rated</span><span><b>" + m.ratedGames + "</b> rated games</span><span><b>" + m.teams4 + "</b> teams with " + m.minGames + "+ games</span>" +
      (m.graded ? "<span>Favorites won <b>" + pct(m.correct / m.graded) + "</b> of " + m.graded + " projected games</span>" : "") +
      "<span>" + (done() ? "Final " + season() + " ratings" : fmtDate(m.asof, true) + " snapshot") + "</span></div>" +
      (early ? '<div class="note"><b>Early-season ratings.</b> Treat a team’s rank as provisional until it has played ' + m.minGames + " rated games. Last season’s rating sets each team’s starting point and fades out completely by " + fade() + " rated games.</div>" : "") +
      (D.teams.some(unplayed) ? '<div class="note"><b>Preseason.</b> Records are projected from the games posted on MaxPreps so far, and update daily as schools add more. Real records start March 6, CHSAA’s first day of games.</div>' : "") +
      '<div class="card"><div class="controls">' +
      '<div class="seg" id="clsSeg"><button data-c="">All</button>' + CLASSES.map(function (c) { return '<button data-c="' + c + '">' + c + "</button>"; }).join("") + "</div>" +
      '<div class="seg" id="rkSeg" title="Which ranking to show"></div>' +
      '<select id="lg" aria-label="League"><option value="">All leagues</option>' + leagues.map(function (l) { return '<option value="' + esc(l) + '">' + esc(l) + "</option>"; }).join("") + "</select>" +
      '<input type="search" id="qs" placeholder="Search schools" aria-label="Search schools">' +
      '<span class="spacer"></span><span class="count" id="cnt"></span></div>' +
      '<div class="tbl-wrap"><table id="rk"><thead></thead><tbody></tbody></table></div><div class="pager" id="pg"></div></div>' +
      '<p class="meta" style="margin-top:10px">ORtg/DRtg: ' + UNITS + ' scored/allowed per game against an average Colorado team on a neutral ' + SITEWORD + '. NetRtg = ORtg − DRtg. ' + (BB || PAST ? "" : "AdjT: possessions per game. ") + 'Luck: wins above what the ratings expect. Strength of schedule: average NetRtg, ORtg and DRtg of opponents played; NCSOS counts only opponents outside the team’s league. Projected records are on each team’s page. Small numbers are statewide ranks (next to the class, the class rank); in a class’s own ranking they rank within that class. Click a team for its schedule.</p>';
    document.getElementById("lg").value = R.league;
    document.getElementById("qs").value = R.qs;
    document.getElementById("clsSeg").addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; R.cls = b.dataset.c; R.page = 0;
      if (R.sort === "rank" || R.sort === "crank") { R.sort = R.cls && R.rankMode === "class" ? "crank" : "rank"; R.dir = 1; }
      syncUrl(); draw(); });
    document.getElementById("rkSeg").addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return;
      R.rankMode = b.dataset.m;
      if (R.sort === "rank" || R.sort === "crank") { R.sort = R.rankMode === "class" ? "crank" : "rank"; R.dir = 1; }
      syncUrl(); draw();
    });
    function syncUrl() {
      history.replaceState(null, "", R.cls ? P + "/?class=" + R.cls + (R.rankMode === "class" ? "&rank=class" : "") : P + "/");
    }
    document.getElementById("lg").addEventListener("change", function (e) { R.league = e.target.value; R.page = 0; draw(); });
    document.getElementById("qs").addEventListener("input", function (e) { R.qs = e.target.value; R.page = 0; draw(); });
    draw();

    function draw() {
      Array.prototype.forEach.call(document.querySelectorAll("#clsSeg button"), function (b) { b.classList.toggle("on", b.dataset.c === R.cls); });
      var byClass = !!R.cls && R.rankMode === "class";
      var rkSeg = document.getElementById("rkSeg");
      rkSeg.style.display = R.cls ? "" : "none";
      rkSeg.innerHTML = R.cls ? '<button data-m="state" class="' + (byClass ? "" : "on") + '">State rank</button><button data-m="class" class="' + (byClass ? "on" : "") + '">' + R.cls + " rank</button>" : "";
      var preseason = D.teams.some(unplayed);
      var hasT = D.teams.some(function (t) { return t.t != null; });      // no tempo in baseball or archived seasons
      var cols = [
        byClass ? ["crank", R.cls, 1] : ["rank", "Rk", 1], ["name", "Team", 1, "l"], ["cls", "Class", 1, "hide-sm"],
        ["w", "W–L", -1, "", preseason ? "Proj" : ""],
        // same order and vertical rules as KenPom's main table; c[4] = group header above the column
        ["em", "NetRtg", -1], ["o", "ORtg", -1, "sep"], ["d", "DRtg", 1], ["t", "AdjT", -1, "hide-sm sep"], ["luck", "Luck", -1, "hide-sm sep"],
        ["sos", "NetRtg", -1, "hide-sm sep", "Strength of Schedule"], ["soso", "ORtg", -1, "hide-sm", "Strength of Schedule"], ["sosd", "DRtg", 1, "hide-sm", "Strength of Schedule"],
        ["ncsos", "NetRtg", -1, "hide-sm sep", "NCSOS"]
      ].filter(function (c) { return c[0] !== "t" || hasT; });
      // value with its statewide rank in small type, as on KenPom
      // small ranks: statewide, or within the class in a class's own ranking (computed here so they never depend on the data file)
      var CR = {};
      {
        var inCls = byClass ? D.teams.filter(function (t) { return t.cls === R.cls; }) : D.teams;
        [["o", -1], ["d", 1], ["t", -1], ["luck", -1], ["sos", -1], ["soso", -1], ["sosd", 1], ["ncsos", -1]].forEach(function (kd) {
          var k = kd[0], dir = kd[1];
          inCls.filter(function (t) { return t[k] != null; }).sort(function (a, b) { return dir * (a[k] - b[k]); })
            .forEach(function (t, i) { (CR[t.id] = CR[t.id] || {})[k] = i + 1; });
        });
      }
      function rk(t, k) { return (CR[t.id] || {})[k]; }
      function rv(v, r, fmt) { return v == null ? "–" : fmt(v) + (r ? '<span class="srk">' + r + "</span>" : ""); }
      function lk(v) { return (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(3).replace(/^0/, ""); }
      function winPct(t) { return unplayed(t) ? t.xw / (t.xw + t.xl) : t.w / Math.max(1, t.w + t.l); }
      var needle = R.qs.trim().toLowerCase();
      var rows = D.teams.filter(function (t) {
        return (!R.cls || t.cls === R.cls) && (!R.league || t.league === R.league) && (!needle || t.name.toLowerCase().indexOf(needle) >= 0);
      });
      rows.sort(function (a, b) {
        var k = R.sort, x = a[k], y = b[k];
        if (k === "w") { x = winPct(a); y = winPct(b); }
        if (x == null) return 1; if (y == null) return -1;
        if (typeof x === "string") return R.dir * x.localeCompare(y);
        return R.dir * (x - y) || a.rank - b.rank;
      });
      var pages = Math.max(1, Math.ceil(rows.length / PAGE));
      R.page = Math.min(R.page, pages - 1);
      var slice = rows.slice(R.page * PAGE, R.page * PAGE + PAGE);
      var grp = "", gi = 0;
      while (gi < cols.length) {
        var c0 = cols[gi], g = c0[4], span = 1;
        while (g && gi + span < cols.length && cols[gi + span][4] === g) span++;
        grp += '<th class="grp nosort ' + (c0[3] || "") + '"' + (span > 1 ? ' colspan="' + span + '"' : "") + ">" + (g || "") + "</th>";
        gi += span;
      }
      document.querySelector("#rk thead").innerHTML = '<tr class="grp-row">' + grp + "</tr><tr>" + cols.map(function (c) {
        var on = R.sort === c[0];
        return '<th data-k="' + c[0] + '" data-d="' + c[2] + '" class="' + (c[3] || "") + (on ? " sorted" : "") + '">' + c[1] + (TIPS[c[0]] ? '<span class="tip" tabindex="0" role="button" aria-label="What is ' + c[1] + '?" data-tip="' + esc(TIPS[c[0]]) + '">i</span>' : "") + (on ? '<span class="arr">' + (R.dir === c[2] ? "▼" : "▲") + "</span>" : "") + "</th>";
      }).join("") + "</tr>";
      document.querySelector("#rk tbody").innerHTML = slice.map(function (t) {
        var pv = prov(t);
        return "<tr" + (pv ? ' class="prov"' : "") + "><td>" + (byClass ? t.crank : t.rank) + '</td><td class="l"><span class="team-cell">' + logo(t) + teamLink(t.id) + (pv ? '<span class="prov-tag" title="Fewer than ' + D.meta.minGames + ' rated games">P</span>' : "") + "</span></td>" +
          '<td class="hide-sm"><span class="cls">' + t.cls + (byClass ? "" : '<span class="srk">' + t.crank + "</span>") + "</span></td><td>" + recCell(t) + "</td>" +
          '<td class="em ' + emCls(t.em) + '">' + sgn(t.em) + '</td><td class="sep">' + rv(t.o, rk(t, "o"), f1) + "</td><td>" + rv(t.d, rk(t, "d"), f1) + "</td>" +
          (!hasT ? "" : '<td class="hide-sm sep">' + rv(t.t, rk(t, "t"), f1) + "</td>") + '<td class="hide-sm sep">' + rv(t.luck, rk(t, "luck"), lk) + "</td>" +
          '<td class="hide-sm sep">' + rv(t.sos, rk(t, "sos"), sgn) + '</td><td class="hide-sm">' + rv(t.soso, rk(t, "soso"), f1) + '</td><td class="hide-sm">' + rv(t.sosd, rk(t, "sosd"), f1) + "</td>" +
          '<td class="hide-sm sep">' + rv(t.ncsos, rk(t, "ncsos"), sgn) + "</td></tr>";
      }).join("") || '<tr><td colspan="13" class="l dim">No teams match.</td></tr>';
      document.getElementById("cnt").textContent = rows.length + " teams";
      document.getElementById("pg").innerHTML = rows.length > PAGE ?
        "<span>" + (R.page * PAGE + 1) + "–" + Math.min(rows.length, (R.page + 1) * PAGE) + " of " + rows.length + '</span><span><button id="pv"' + (R.page ? "" : " disabled") + '>Previous</button> <button id="nx"' + (R.page < pages - 1 ? "" : " disabled") + ">Next</button></span>" : "<span>" + rows.length + " teams</span>";
      var pv = document.getElementById("pv"), nx = document.getElementById("nx");
      if (pv) pv.onclick = function () { R.page--; draw(); };
      if (nx) nx.onclick = function () { R.page++; draw(); };
      Array.prototype.forEach.call(document.querySelectorAll("#rk th[data-k]"), function (th) {
        th.onclick = function () { var k = th.dataset.k; if (R.sort === k) R.dir = -R.dir; else { R.sort = k; R.dir = +th.dataset.d; } draw(); };
      });
    }
  }

  /* ---- team page ---- */
  var TSC = "state", TST = null;            // which rank the team pages show; teamstats.json once loaded (false = this season has none)
  // Scouting report rows: [key, label, tip, what's good on offense (1 high, -1 low, 0 style only)]. Defense is the reverse. Keys as in scripts/teamstats.py.
  var TSTATS = [
    ["Four Factors"],
    ["efg", "Effective FG%", "Field-goal percentage with a three counted as 1.5 makes, because it’s worth 1.5 times as much.", 1],
    ["to", "Turnover %", "Share of possessions that end in a turnover.", -1],
    ["or", "Off. rebound %", "Share of the available rebounds on a team’s own misses that it gets back. Defense: what opponents get back.", 1],
    ["ftr", "FTA / FGA", "Free throws attempted for every 100 shots. Shows how often a team gets to the line.", 1],
    ["Shooting and turnovers"],
    ["p3", "3P%", "", 1], ["p2", "2P%", "", 1], ["ft", "FT%", "", 1],
    ["blk", "Block %", "Share of two-point shots that get blocked. Offense: a team’s own shots that opponents block.", -1],
    ["stl", "Steal %", "Share of possessions that end in a steal. Offense: how often opponents steal the ball from this team.", -1],
    ["nst", "Non-steal TO %", "Turnovers that aren’t steals, such as travels, charges and passes out of bounds, as a share of possessions.", -1],
    ["Style"],
    ["r3", "3PA / FGA", "Share of shots that are threes.", 0],
    ["ast", "Assists / FGM", "Share of made baskets that came off an assist.", 0],
    ["Where the points come from"],
    ["d3", "3-pointers", "Share of points scored on threes.", 0], ["d2", "2-pointers", "Share of points scored on twos.", 0], ["d1", "Free throws", "Share of points scored on free throws.", 0]
  ];
  function scope(t) { return D.teams.filter(function (x) { return TSC === "state" || x.cls === t.cls; }); }
  function rankIn(t, get, dir) {            // {r: rank, n: teams ranked, avg} of t among its state or class; ties share the better rank
    var v = get(t), xs = scope(t).map(get).filter(function (x) { return x != null; });
    return { r: v == null ? null : 1 + xs.filter(function (x) { return dir * (x - v) > 0; }).length, n: xs.length, avg: xs.length ? xs.reduce(function (a, b) { return a + b; }, 0) / xs.length : null };
  }
  function scoutCard(t) {
    var S = TST && TST.t[t.id], ix = {};
    if (TST) TST.stats.forEach(function (k, i) { ix[k] = i; });
    function of(side, k) { return function (x) { var z = TST && TST.t[x.id]; return z ? z[side][ix[k]] : null; }; }
    function shade(k, good) {               // green = near the top, red = near the bottom; style stats: orange = high, blue = low
      if (k.r == null || k.n < 5) return "";
      var x = 1 - 2 * (k.r - 1) / (k.n - 1), a = Math.abs(x) < 0.15 ? 0 : 0.42 * Math.abs(x);
      return a ? ' style="background:rgba(' + (good ? x > 0 ? "46,160,67," : "214,69,65," : x > 0 ? "227,130,30," : "66,103,210,") + a.toFixed(2) + ')"' : "";
    }
    function cell(get, dir, good, fmt, span) {
      var k = rankIn(t, get, dir), v = get(t);
      return "<td" + (span ? ' colspan="2"' : "") + shade(k, good) + ">" + (v == null ? '<span class="dim">—</span>' : fmt(v) + '<span class="srk">' + k.r + "</span>") + "</td>";
    }
    function row(label, tip, cells, avg) {
      return '<tr><td class="l">' + label + (tip ? '<span class="tip" tabindex="0" role="button" aria-label="What is ' + label + '?" data-tip="' + esc(tip) + '">i</span>' : "") + "</td>" + cells + '<td class="dim">' + avg + "</td></tr>";
    }
    function sect(x) { return '<tr class="ts-h"><th colspan="4">' + x + "</th></tr>"; }
    function key(k) { return function (x) { return x[k]; }; }
    function mean(get, fmt) { var a = rankIn(t, get, 1).avg; return a == null ? "—" : fmt(a); }
    function two(x) { return (x / 100).toFixed(2); }
    var out = row("Adj. efficiency", "Points scored and allowed per game against an average Colorado team. Same as ORtg and DRtg on the rankings page.", cell(key("o"), 1, 1, f1) + cell(key("d"), -1, 1, f1), mean(key("o"), f1));
    if (t.t != null) out += row("Adj. tempo", "Possessions per game against an average opponent. Rank 1 is the fastest.", cell(key("t"), 1, 0, f1, true), mean(key("t"), f1));
    if (S) {
      out += row("Points / possession", "Points scored and allowed per possession, not adjusted for opponents.", cell(of("o", "ppp"), 1, 1, two) + cell(of("d", "ppp"), -1, 1, two), mean(of("o", "ppp"), two));
      TSTATS.forEach(function (x) {
        if (x.length === 1) { out += sect(x[0]); return; }
        var g = x[3];
        out += row(x[1], x[2], cell(of("o", x[0]), g || 1, g, f1) + cell(of("d", x[0]), g ? -g : 1, g, f1), mean(of("o", x[0]), f1));
      });
    }
    out += sect("Strength of schedule") +
      row("Opponents’ ratings", "Average ORtg and DRtg of the opponents played. Rank 1 is the toughest.", cell(key("soso"), 1, 0, f1) + cell(key("sosd"), -1, 0, f1), mean(key("soso"), f1)) +
      row("Overall", "Average NetRtg of the opponents played.", cell(key("sos"), 1, 0, sgn, true), mean(key("sos"), sgn)) +
      (t.ncsos != null ? row("Non-league", "Average NetRtg of non-league opponents.", cell(key("ncsos"), 1, 0, sgn, true), mean(key("ncsos"), sgn)) : "");
    var note = "";
    if (S) {
      var n = S.n;
      note = "Offense uses " + n[1] + " and defense " + n[2] + " of " + esc(t.name) + "’s " + n[0] + " games, the ones with a complete box score on MaxPreps. " +
        (n[1] < TST.min ? "Offense stats appear once the team has entered at least " + TST.min + ". " : n[2] < TST.min ? "Defense stats appear once opponents have entered at least " + TST.min + ". " : "") +
        "Small numbers are ranks among " + (TSC === "state" ? "all Colorado teams" : t.cls + " teams") + " with enough box scores.";
    }
    return '<div class="card ts"><div class="tbl-wrap"><table><thead><tr><th class="l nosort">Stat</th><th class="nosort">Offense</th><th class="nosort">Defense</th><th class="nosort">' + (TSC === "state" ? "State" : t.cls) + ' avg</th></tr></thead><tbody>' + out + "</tbody></table></div></div>" +
      (note ? '<p class="meta" style="margin-top:10px">' + note + "</p>" : "");
  }
  function viewTeam(id) {
    var t = T[id];
    if (!t) { main.innerHTML = '<p class="empty">Team not found. <a href="' + P + '/">Back to rankings</a></p>'; return; }
    setTitle(t.name);
    if (q().get("rank") === "class") TSC = "class"; else if (q().get("rank") === "state") TSC = "state";
    var gs = D.games.filter(function (g) { return g.a === id || g.h === id; }).sort(function (a, b) { return a.date < b.date ? -1 : a.date > b.date ? 1 : 0; });
    var clsCount = D.teams.filter(function (x) { return x.cls === t.cls; }).length;
    var tile = function (k, v, r) { return '<div class="tile"><div class="k">' + k + '</div><div class="v">' + v + '</div><div class="r">' + (r || "&nbsp;") + "</div></div>"; };
    main.innerHTML =
      '<p class="kicker"><a href="' + P + '/" data-nav>Rankings</a> · ' + esc(t.league || "Class " + t.cls) + "</p>" +
      '<div class="team-head">' + logo(t) + "<div><h1>" + esc(t.name) + champ(t.id) + '</h1><div class="meta"><span class="cls">' + t.cls + "</span> &nbsp;#" + t.rank + " in Colorado · #" + t.crank + " of " + clsCount + " in " + t.cls + (champ(t.id) ? " · <b>" + finish(t.id) + "</b>" : "") +
      (t.link ? ' · <a href="' + esc(t.link) + '" target="_blank" rel="noopener">MaxPreps</a>' : "") + "</div></div></div>" +
      (prov(t) ? '<div class="note"><b>Provisional.</b> ' + esc(t.name) + " has " + t.n + " rated game" + (t.n === 1 ? "" : "s") + "; its rating still leans on last season (prior " + sgn(t.prior) + ").</div>" : "") +
      '<div class="ts-bar"><div class="seg" id="tsSeg" aria-label="Which ranks to show"><button data-m="state">State rank</button><button data-m="class">' + t.cls + ' rank</button></div><a href="#sched" id="toSched">Schedule ↓</a></div>' +
      '<div id="tstats"></div>' +
      '<h2 id="sched">Schedule</h2>' +
      '<div class="card"><div class="tbl-wrap"><table><thead><tr><th class="l nosort">Date</th><th class="l nosort">Opponent</th><th class="nosort hide-sm">Opp rk</th><th class="l nosort">Result / projection</th><th class="nosort">Win %</th></tr></thead><tbody>' +
      gs.map(function (g) {
        var home = g.h === id, oid = home ? g.a : g.h, on = home ? g.an : g.hn, o = T[oid];
        var ms = home ? g.hs : g.as, os = home ? g.as : g.hs;
        var res = "", wp = "";
        if (g.st === "F") {
          var w = ms > os;
          res = ms === os ? "T " + ms + "–" + os : '<span class="' + (w ? "res-w" : "res-l") + '">' + (w ? "W" : "L") + "</span> " + ms + "–" + os;
          if (hasRecap(g)) res = '<a class="rl" href="' + gameUrl(g) + '" data-nav title="Projection vs. result">' + res + "</a>";
          if (g.pj) { var pp = home ? g.pj.hp : 1 - g.pj.hp; wp = '<span class="dim">' + pct(pp) + "</span>"; res += ' <span class="dim">(proj ' + (home ? g.pj.hs + "–" + g.pj.as : g.pj.as + "–" + g.pj.hs) + ")</span>"; }
          if (g.ff) res += ' <span class="dim">· forfeit</span>';
          else if (!g.rated) res += ' <span class="dim">· unrated</span>';
        } else if (g.st === "S") {
          if (g.pj) {
            var p = home ? g.pj.hp : 1 - g.pj.hp;
            res = '<span class="dim">' + (p >= 0.5 ? "W" : "L") + " " + (home ? g.pj.hs + "–" + g.pj.as : g.pj.as + "–" + g.pj.hs) + "</span>";
            wp = pct(p) + '<span class="pbar"><i style="width:' + Math.round(p * 100) + '%"></i></span>';
          } else res = '<span class="dim">' + esc(g.t || "Scheduled") + "</span>";
        } else res = '<span class="dim">No score reported</span>';
        return '<tr><td class="l">' + fmtDate(g.date) + '</td><td class="l"><span class="team-cell">' + (g.n ? '<span title="Neutral site' + (g.tn ? ": " + esc(g.tn) : "") + '">n</span>' : home ? "vs" : "@") + " " + logo(o) + teamLink(oid, on) + '</span></td><td class="hide-sm">' + (o ? o.rank : "—") + '</td><td class="l">' + res + "</td><td>" + wp + "</td></tr>";
      }).join("") + "</tbody></table></div></div>" +
      '<p class="meta" style="margin-top:10px">“n” marks a neutral site (no home-' + (BB ? "field" : "court") + ' edge); a tournament host keeps ' + (BB ? "it" : "home court") + '. Finals show the last projection made before game day. ' + (BB ? "Forfeits count in the record but not the ratings." : "Games against opponents without a MaxPreps rating are unrated.") + '</p>' + (BB ? '<div id="teamPl"></div>' : "");
    function stats() {
      function rk(get, dir, word) { var k = rankIn(t, get, dir); return "#" + k.r + (TSC === "state" ? " " + (word || "statewide") : " " + (word ? word + " in " : "in ") + t.cls); }
      function key(k) { return function (x) { return x[k]; }; }
      document.getElementById("tstats").innerHTML = '<div class="tiles">' +
        tile("Record", wl(t), done() ? "" : "Projected " + projWL(t)) +
        tile("NetRtg", '<span class="' + emCls(t.em) + '">' + sgn(t.em) + "</span>", "#" + (TSC === "state" ? t.rank + " statewide" : t.crank + " in " + t.cls)) +
        tile("ORtg", f1(t.o), rk(key("o"), 1)) + tile("DRtg", f1(t.d), rk(key("d"), -1)) +
        (t.t != null ? tile("AdjT", f1(t.t), rk(key("t"), 1, "fastest")) : "") +
        (t.luck != null ? tile("Luck", (t.luck > 0 ? "+" : t.luck < 0 ? "−" : "") + Math.abs(t.luck).toFixed(3).replace(/^0/, ""), rk(key("luck"), 1, "luckiest")) : "") +
        tile(BB ? "Runs / game" : "PPG", f1(t.ppg), "Allowed " + f1(t.papg)) +
        tile("SOS", sgn(t.sos), t.sos != null ? rk(key("sos"), 1, "toughest") : "") +
        (t.ncsos != null ? tile("NCSOS", sgn(t.ncsos), rk(key("ncsos"), 1, "toughest")) : "") + "</div>" +
        (BB || !TST ? "" : "<h2>Scouting report</h2>" + scoutCard(t));
      Array.prototype.forEach.call(document.querySelectorAll("#tsSeg button"), function (b) { b.classList.toggle("on", b.dataset.m === TSC); });
    }
    document.getElementById("tsSeg").addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return; TSC = b.dataset.m;
      history.replaceState(null, "", P + "/?team=" + id + (TSC === "class" ? "&rank=class" : "")); stats();
    });
    document.getElementById("toSched").addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); document.getElementById("sched").scrollIntoView({ behavior: "smooth" }); });
    stats();
    if (!BB && !PAST && TST == null) {
      fetch(DATA + "teamstats.json").then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (x) { TST = x; }, function () { TST = false; })
        .then(function () { if (TST && q().get("team") === id) stats(); });
    }
    if (BB) teamPlayers(id);
  }

  /* ---- finished game: projection vs. result ---- */
  function gameUrl(g) { return P + "/?game=" + g.id; }
  function hasRecap(g) { return g.st === "F" && g.pj && !g.ff; }
  function viewGame(id) {
    var g = D.games.filter(function (x) { return x.id === id; })[0];
    if (!g) { main.innerHTML = '<p class="empty">Game not found. <a href="' + P + '/?view=scoreboard">Back to the scoreboard</a></p>'; return; }
    var an = T[g.a] ? T[g.a].name : g.an, hn = T[g.h] ? T[g.h].name : g.hn, unit = BB ? "run" : "point";
    setTitle(an + (g.n ? " vs. " : " at ") + hn);
    var head = '<p class="kicker"><a href="' + P + "/?view=scoreboard&date=" + g.date + '" data-nav>Scoreboard</a> · ' + fmtDate(g.date, true) + "</p>" +
      "<h1>" + esc(an) + (g.n ? " vs. " : " at ") + esc(hn) + '</h1><div class="recap"><div class="games one">' + gameCard(g, "", true) + "</div>";
    if (!hasRecap(g)) {
      main.innerHTML = head + '<p class="empty">' + (g.st === "S" ? "This page fills in after the game is final." : g.ff ? "Forfeits aren’t compared with the projection." : "No projection was saved before this game, so there’s nothing to compare.") + "</p></div>";
      return;
    }
    var pj = g.pj, off = Math.round((g.hs - g.as - pj.m) * 10) / 10, better = off > 0 ? hn : an, n = Math.abs(off).toFixed(1);
    var line = n === "0.0" ? "The margin landed right on the projection." : esc(better) + " finished " + n + " " + unit + (n === "1.0" ? "" : "s") + " better on the margin than projected.";
    // the difference is taken from the numbers as shown, so each row adds up
    function row(nm, c, a, b, d) {
      a = a.toFixed(d); b = b.toFixed(d); var x = (b - a).toFixed(d);
      return '<tr><td class="l ' + c + '">' + nm + "</td><td>" + a + "</td><td>" + b + "</td><td>" + (+x > 0 ? "+" + x : +x < 0 ? "−" + x.slice(1) : (0).toFixed(d)) + "</td></tr>";
    }
    var tp = pj.hs + pj.as, tf = g.hs + g.as, both = pj.ps && g.po, pts = " " + unit + "s", pace = "", notes = [];
    var rows = row(esc(an) + pts, "aw", pj.as, g.as, 0) + row(esc(hn) + pts, "hm", pj.hs, g.hs, 0) + row("Combined" + pts, "", tp, tf, 0);
    if (both) {
      rows += row("Possessions", "", pj.ps, g.po, 1) + row(esc(an) + " PPP", "aw", pj.as / pj.ps, g.as / g.po, 2) + row(esc(hn) + " PPP", "hm", pj.hs / pj.ps, g.hs / g.po, 2);
      var adj = Math.round(tp / pj.ps * g.po), dv = tf - adj;
      pace = '<div class="pace"><b>' + adj + " projected combined points at " + g.po.toFixed(1) + " possessions</b><span>" + tf + " actually scored · " + (dv ? (dv > 0 ? "+" : "−") + Math.abs(dv) + " vs. the pace-adjusted projection." : "right on the pace-adjusted projection.") + "</span></div>";
      notes.push("PPP = points per possession. Final possessions are estimated from the posted box score" + (pj.pr ? "; projected possessions were rebuilt later using only games through the projection date" : "") + ".");
    } else if (!BB && !PAST) notes.push("Possessions and points per possession show up when MaxPreps has a usable box score for the game.");
    if (pj.asof) notes.push("Projection made " + fmtDate(pj.asof) + ".");
    notes.push("The margin comparison uses the projection before rounding.");
    main.innerHTML = head + '<div class="card pvr"><div class="hd"><h2>Projection vs. result</h2><p>' + line + "</p></div>" +
      '<table><thead><tr><th class="l nosort">Metric</th><th class="nosort">Projected</th><th class="nosort">Final</th><th class="nosort">Difference</th></tr></thead><tbody>' + rows + "</tbody></table>" + pace +
      '<p class="nt">' + notes.join(" ") + "</p></div>" + (g.url ? '<p class="meta"><a href="' + esc(g.url) + '" target="_blank" rel="noopener">Game on MaxPreps</a></p>' : "") + "</div>";
  }

  // rkCls: when set (e.g. "4A"), show each team's class rank instead of its state rank; teams from
  // another class get a small class tag so their number reads as that class's rank
  function gameCard(g, rkCls, solo) {
    var a = T[g.a], h = T[g.h], fin = g.st === "F", pj = g.pj;
    var aw = fin && g.as > g.hs, hw = fin && g.hs > g.as;
    function row(t, id, nm, sc, win, p) {
      var rk = t ? (rkCls ? t.crank : t.rank) : "", tag = t && rkCls && t.cls !== rkCls ? '<span class="cls" title="' + t.cls + ' rank">' + t.cls + "</span>" : "";
      return '<div class="row ' + (fin && g.as !== g.hs ? (win ? "win" : "lose") : "") + '"><span class="rk"' + (t ? ' title="' + (rkCls ? t.cls + " rank" : "State rank") + '"' : "") + ">" + rk + "</span>" + logo(t) + '<span class="nm">' + teamLink(id, nm) + "</span>" + tag +
        (pj ? '<span class="wp">' + pct(p) + "</span>" : "") + '<span class="sc">' + (fin ? sc : pj ? (id === g.h ? pj.hs : pj.as) : "") + "</span></div>";
    }
    var foot = fin ? (g.ff ? "Forfeit" : "Final") : g.st === "S" ? esc(g.t || "Scheduled") : "No score reported";
    if (g.n || g.tn) foot += ' <span class="site" title="' + esc(g.tn || "") + '">· ' + (g.n ? "Neutral" : "") + (g.n && g.tn ? " · " : "") + esc(g.tn || "") + "</span>";
    var right = "";
    if (pj) {
      var favHome = pj.hp >= 0.5;
      if (fin) {
        var upset = (favHome && aw) || (!favHome && hw);
        right = (upset ? '<span class="upset">Upset · </span>' : "") + "Proj " + pj.as + "–" + pj.hs + (hasRecap(g) && !solo ? ' · <a href="' + gameUrl(g) + '" data-nav>vs. result ›</a>' : "");
      } else right = "Projected";
    }
    return '<div class="game">' + row(a, g.a, g.an, g.as, aw, pj ? 1 - pj.hp : 0) + row(h, g.h, g.hn, g.hs, hw, pj ? pj.hp : 0) + '<div class="ft"><span>' + foot + "</span><span>" + right + "</span></div></div>";
  }

  function viewScoreboard() {
    setTitle("Scoreboard");
    var p = q(), dates = Array.from(new Set(D.games.map(function (g) { return g.date; }))).sort();
    var today = D.meta.asof, date = p.get("date");
    if (!date) { date = dates.filter(function (d) { return d >= today; })[0] || dates[dates.length - 1]; }
    var cls = CLASSES.indexOf(p.get("class")) >= 0 ? p.get("class") : "";
    var byClass = !!cls && p.get("rank") !== "state";      // a class filter shows class ranks unless State rank is picked
    function inCls(id) { return !cls || (T[id] && T[id].cls === cls); }
    function url(d, c, st) { return P + "/?view=scoreboard&date=" + d + (c ? "&class=" + c + (st ? "&rank=state" : "") : ""); }
    var keepSt = !byClass;
    var dayAll = D.games.filter(function (g) { return g.date === date && g.a && g.h; });
    var gs = dayAll.filter(function (g) { return inCls(g.a) || inCls(g.h); });
    // order: best-ranked team in the game (state rank; within the selected class when filtering)
    function key(g) {
      return Math.min.apply(null, [g.a, g.h].map(function (id) { var t = T[id]; return t && inCls(id) ? (cls ? t.crank : t.rank) : 999; }));
    }
    gs.sort(function (x, y) { return key(x) - key(y); });
    var other = cls ? 0 : D.games.filter(function (g) { return g.date === date && !(g.a && g.h); }).length;
    var i = dates.indexOf(date);
    var prev = i > 0 ? dates[i - 1] : null, next = i >= 0 && i < dates.length - 1 ? dates[i + 1] : null;
    if (i < 0) { prev = dates.filter(function (d) { return d < date; }).pop(); next = dates.filter(function (d) { return d > date; })[0]; }
    var fins = gs.filter(function (g) { return g.st === "F" && g.pj && !g.ff && g.as !== g.hs; }), right = fins.filter(function (g) { return (g.pj.hp >= 0.5) === (g.hs > g.as); }).length;
    main.innerHTML = '<p class="kicker">Scoreboard</p><h1>' + fmtDate(date, true) + "</h1>" +
      '<div class="date-nav"><button id="pv"' + (prev ? "" : " disabled") + '>‹ Prev</button><input type="date" id="dp" value="' + date + '"><button id="nx"' + (next ? "" : " disabled") + '>Next ›</button>' +
      '<div class="seg" id="sbCls"><button data-c=""' + (cls ? "" : ' class="on"') + '>All</button>' + CLASSES.map(function (c) { return '<button data-c="' + c + '"' + (c === cls ? ' class="on"' : "") + ">" + c + "</button>"; }).join("") + "</div>" +
      (cls ? '<div class="seg" id="sbRk" title="Which ranking to show"><button data-m="state"' + (byClass ? "" : ' class="on"') + '>State rank</button><button data-m="class"' + (byClass ? ' class="on"' : "") + ">" + cls + " rank</button></div>" : "") +
      '<span class="meta">' + gs.length + (cls ? " game" + (gs.length === 1 ? "" : "s") + " involving " + cls + " teams" : " Colorado matchup" + (gs.length === 1 ? "" : "s")) + (other ? " · " + other + " vs out-of-state/unclassified" : "") + (fins.length ? " · favorites " + right + "–" + (fins.length - right) : "") + "</span></div>" +
      (gs.length ? '<div class="games">' + gs.map(function (g) { return gameCard(g, byClass ? cls : ""); }).join("") + "</div>" : '<p class="empty">' + (cls && dayAll.length ? "No " + cls + " games on this date." : "No games between Colorado teams on this date.") + "</p>");
    document.getElementById("pv").onclick = function () { if (prev) go(url(prev, cls, keepSt)); };
    document.getElementById("nx").onclick = function () { if (next) go(url(next, cls, keepSt)); };
    document.getElementById("dp").onchange = function (e) { if (e.target.value) go(url(e.target.value, cls, keepSt)); };
    document.getElementById("sbCls").onclick = function (e) {
      var b = e.target.closest("button"); if (!b) return;
      history.replaceState(null, "", url(date, b.dataset.c, keepSt)); viewScoreboard();
    };
    var sbRk = document.getElementById("sbRk");
    if (sbRk) sbRk.onclick = function (e) {
      var b = e.target.closest("button"); if (!b) return;
      history.replaceState(null, "", url(date, cls, b.dataset.m === "state")); viewScoreboard();
    };
  }

  /* ---- starting pitchers (baseball matchups) ---- */
  var PITCH = null, BATS = null;    // {team id: [pitcher]} and {w: runs per unit, t: {team id: [hitter]}}, loaded the first time the matchup page opens
  function avg3(x) { return x == null || isNaN(x) ? "—" : x.toFixed(3).replace(/^0/, ""); }
  function dayAdd(d, n) { var x = new Date(d + "T12:00:00Z"); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); }
  function mdy(d) { return new Date(d + "T12:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" }); }
  function restDays(p) { return p >= 86 ? 3 : p >= 61 ? 2 : p >= 36 ? 1 : 0; }      // CHSAA varsity table
  function odds(p) { return p < .005 ? "less than 1%" : p > .995 ? "over 99%" : pct(p); }
  function innings(ip) { var t = Math.round(ip * 3); return Math.floor(t / 3) + (t % 3 ? "." + t % 3 : ""); }
  function pitcherRest(p, date) {
    if (SB) { var o = p.o[p.o.length - 1]; return { txt: o ? "Last pitched " + mdy(o[0]) + (o[1] ? ": " + o[1] + " pitches." : ".") : "" }; }   // no pitch limits in softball
    var by = {}, last = "", missing = false;
    p.o.forEach(function (o) { if (o[0] < date) { by[o[0]] = (by[o[0]] || 0) + (o[1] || 0); if (o[0] >= last) { missing = (o[0] === last && missing) || o[1] == null; last = o[0]; } } });
    if (!last) return { txt: "No earlier outings this season." };
    if (missing) return { txt: "Last pitched " + mdy(last) + "; pitch count not entered." };
    var n = by[last], before = by[dayAdd(last, -1)] || 0, need = restDays(n);
    if (before) need = Math.max(need, 1, restDays(n + before));                // two days in a row: at least one day off
    var ok = dayAdd(last, need + 1), txt = "Last pitched " + mdy(last) + ": " + n + " pitches" + (before ? " (" + before + " the day before)" : "") + ".";
    if (date < ok) return { bad: true, txt: txt + " Needs rest, can pitch again " + mdy(ok) + "." };
    if (last === dayAdd(date, -1)) return { txt: txt + " Pitched the day before, so limited to " + (60 - n) + " pitches." };
    return { txt: txt + " Rested." };
  }

  function viewMatchups() {
    setTitle("Matchups");
    var p = q(), sorted = D.teams.slice().sort(function (a, b) { return a.name.localeCompare(b.name); });
    var opts = sorted.map(function (t) { return '<option value="' + t.id + '">' + esc(t.name) + " (" + t.cls + ")</option>"; }).join("");
    main.innerHTML = '<p class="kicker">Matchups</p><h1>Project any game</h1><p class="sub">Pick two Colorado teams to see a projected score and win chance from current ratings.</p>' +
      '<div class="card"><div class="mu-pick"><div><label for="ta">Away / team 1</label><select id="ta"><option value="">Select a team…</option>' + opts + '</select></div>' +
      '<div><label for="site">Site</label><select id="site"><option value="h">Team 2 home</option><option value="n">Neutral</option><option value="a">Team 1 home</option></select></div>' +
      '<div><label for="th">Home / team 2</label><select id="th"><option value="">Select a team…</option>' + opts + '</select></div></div>' +
      (BB ? '<div class="mu-pick mu-sp' + (SB ? " two" : "") + '" id="sp" hidden><div><label for="pa">Starting pitcher, team 1</label><select id="pa"></select><p class="meta" id="pai"></p></div>' +
        '<div' + (SB ? " hidden" : "") + '><label for="pd">Game date</label><input type="date" id="pd"></div>' +
        '<div><label for="ph">Starting pitcher, team 2</label><select id="ph"></select><p class="meta" id="phi"></p></div></div>' +
        '<div class="mu-lu" id="lu" hidden><details id="la"><summary></summary><div class="lu-list"></div></details><details id="lh"><summary></summary><div class="lu-list"></div></details></div>' : "") +
      '<div class="mu-out" id="mo"></div></div>';
    var ta = document.getElementById("ta"), th = document.getElementById("th"), site = document.getElementById("site");
    ta.value = p.get("a") && T[p.get("a")] ? p.get("a") : "";
    th.value = p.get("h") && T[p.get("h")] ? p.get("h") : "";
    site.value = p.get("site") || "h";
    var sp = BB && { a: document.getElementById("pa"), h: document.getElementById("ph"), d: document.getElementById("pd"), want: { a: p.get("pa"), h: p.get("ph") }, team: {} };
    if (sp) {
      sp.d.value = /^\d{4}-\d{2}-\d{2}$/.test(p.get("d") || "") ? p.get("d") : D.meta.asof;
      if (!PITCH) fetch(DATA + "pitchers.json", { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; }).then(function (x) { PITCH = x; if (document.getElementById("pa") === sp.a) draw(); });
      if (!BATS) fetch(DATA + "lineups.json", { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; }).then(function (x) { BATS = x.t ? x : { w: 0, t: {} }; if (document.getElementById("pa") === sp.a) draw(); });
      ["a", "h"].forEach(function (k) {        // lineup check boxes: remember who was switched in or out
        var box = document.getElementById("l" + k);
        box.addEventListener("change", function (e) { var i = e.target.value, w = lu[k].flip, at = w.indexOf(i); if (at < 0) w.push(i); else w.splice(at, 1); draw(); });
        box.addEventListener("click", function (e) { if (e.target.closest("button")) { lu[k].flip = []; draw(); } });
      });
    }
    // lineups: the usual nine unless changed. flip = hitters switched in or out, kept in the link
    var lu = { a: { flip: (p.get("la") || "").split(".").filter(Boolean) }, h: { flip: (p.get("lh") || "").split(".").filter(Boolean) } };
    function lineups(A, H) {
      var wrap = document.getElementById("lu"), out = {};
      wrap.hidden = !(BATS && A && H && A !== H && (BATS.t[A.id] || BATS.t[H.id]));
      if (!BATS) return out;
      [["a", A], ["h", H]].forEach(function (x) {
        var k = x[0], t = x[1], box = document.getElementById("l" + k), list = (t && BATS.t[t.id]) || [], L = lu[k];
        if (L.team && L.team !== (t && t.id)) L.flip = [];
        L.flip = L.flip.filter(function (i) { return list.some(function (b) { return b.id === i; }); });
        var on = list.filter(function (b) { return !!b.u !== (L.flip.indexOf(b.id) >= 0); });
        if (t && L.team !== t.id) box.querySelector(".lu-list").innerHTML = '<p class="meta"></p>' + list.map(function (b) {
          return '<label><input type="checkbox" value="' + b.id + '"><span>' + esc(b.n) + '</span><span class="meta">' + avg3(b.h / b.ab) + " avg · " + avg3((b.h + b.bb) / (b.ab + b.bb + b.sf)) + " OBP · " + b.pa + " PA</span></label>";
        }).join("") + '<button type="button">Back to the usual lineup</button>';
        L.team = t && t.id;
        box.hidden = !list.length;
        if (!list.length) return;
        Array.prototype.forEach.call(box.querySelectorAll("input"), function (c) { c.checked = on.some(function (b) { return b.id === c.value; }); });
        var n = on.length, e = 0;
        list.forEach(function (b) { e += (on.indexOf(b) >= 0 ? b.r : 0) - (b.u ? b.r : 0); });
        box.querySelector("summary").innerHTML = "Lineup, " + esc(t.name) + ': <b class="' + (n === 9 ? "" : "rest-bad") + '">' + (n !== 9 ? n + " of 9 picked" : L.flip.length ? L.flip.length / 2 + (L.flip.length === 2 ? " change" : " changes") : "usual nine") + "</b>";
        box.querySelector(".lu-list .meta").textContent = n === 9 ? "Uncheck a hitter, then check the replacement." : n < 9 ? "Pick " + (9 - n) + " more. Until then the usual nine is used." : "Take out " + (n - 9) + ". Until then the usual nine is used.";
        box.querySelector("button").hidden = !L.flip.length;
        out[k] = { flip: L.flip, e: n === 9 ? BATS.w * e / 9 : 0, changed: n === 9 && L.flip.length > 0 };
      });
      return out;
    }
    function pickers(A, H) {                 // fill the pitcher menus; returns the chosen pitchers
      var box = document.getElementById("sp"), out = {};
      box.hidden = !(PITCH && A && H && A !== H && (PITCH[A.id] || PITCH[H.id]));
      if (!PITCH) return out;
      [["a", A], ["h", H]].forEach(function (x) {
        var k = x[0], t = x[1], el = sp[k], list = (t && PITCH[t.id]) || [], info = document.getElementById("p" + k + "i");
        if (sp.team[k] !== (t && t.id)) {
          el.innerHTML = '<option value="">Team average</option>' + list.map(function (q) { return '<option value="' + q.id + '">' + esc(q.n) + " · " + innings(q.ip) + " IP" + (q.gs ? " · " + q.gs + (q.gs === 1 ? " start" : " starts") : "") + "</option>"; }).join("");
          el.disabled = !list.length; sp.team[k] = t && t.id;
          el.value = list.some(function (q) { return q.id === sp.want[k]; }) ? sp.want[k] : ""; sp.want[k] = null;
        }
        var q = list.filter(function (q) { return q.id === el.value; })[0];
        out[k] = q;
        if (!q) { info.innerHTML = list.length ? "" : "No pitching stats on MaxPreps."; return; }
        var r = pitcherRest(q, sp.d.value || D.meta.asof);
        info.innerHTML = q.k + " strikeouts, " + q.bb + " walks in " + innings(q.ip) + ' innings.<br><span class="' + (r.bad ? "rest-bad" : "") + '">' + esc(r.txt) + "</span>";
      });
      return out;
    }
    function draw() {
      var A = T[ta.value], H = T[th.value], s = site.value;
      history.replaceState(null, "", P + "/?view=matchups" + (A ? "&a=" + A.id : "") + (H ? "&h=" + H.id : "") + (A || H ? "&site=" + s : ""));
      var pk = sp ? pickers(A, H) : {};
      if (pk.a || pk.h) history.replaceState(null, "", location.pathname + location.search + (pk.a ? "&pa=" + pk.a.id : "") + (pk.h ? "&ph=" + pk.h.id : "") + (SB ? "" : "&d=" + sp.d.value));
      var lk = sp ? lineups(A, H) : {};
      if (sp && !BATS) lk = { a: { flip: lu.a.flip }, h: { flip: lu.h.flip } };       // still loading: keep the link's changes
      ["a", "h"].forEach(function (k) { if (lk[k] && lk[k].flip.length) history.replaceState(null, "", location.pathname + location.search + "&l" + k + "=" + lk[k].flip.join(".")); });
      if (!A || !H) { document.getElementById("mo").innerHTML = '<p class="empty">Choose ' + (!A && !H ? "two teams" : "a second team") + " to see the projection.</p>"; return; }
      if (A === H) { document.getElementById("mo").innerHTML = '<p class="empty">Pick two different teams.</p>'; return; }
      var ea = pk.a ? pk.a.e : 0, eh = pk.h ? pk.h.e : 0;
      var la = lk.a && lk.a.e || 0, lh = lk.h && lk.h.e || 0, swapped = (lk.a && lk.a.changed) || (lk.h && lk.h.changed);
      function run(x, y, u, v) { return s === "a" ? project(A.id, H.id, false, x, y, u, v) : project(H.id, A.id, s === "n", y, x, v, u); }
      var r = run(ea, eh, la, lh), r0 = pk.a || pk.h || swapped ? run(0, 0, 0, 0) : null;
      var pa = s === "a" ? r.hp : 1 - r.hp, sa = s === "a" ? r.hs : r.as, sh = s === "a" ? r.as : r.hs;
      var cmp = [["NetRtg", "em", -1, sgn], ["ORtg", "o", -1, f1], ["DRtg", "d", 1, f1], ["SOS", "sos", -1, sgn], ["Record", null]];
      document.getElementById("mo").innerHTML =
        '<div class="mu-score"><div>' + logo(A) + '<div class="nm">' + teamLink(A.id) + '</div><div class="big">' + sa + '</div><div class="meta">' + pct(pa) + '</div></div><div class="meta">' + (s === "n" ? "neutral" : "") + '</div><div>' + logo(H) + '<div class="nm">' + teamLink(H.id) + '</div><div class="big">' + sh + '</div><div class="meta">' + pct(1 - pa) + "</div></div></div>" +
        '<div class="wpbar"><i style="width:' + (pa * 100).toFixed(1) + '%;background:var(--accent)"></i><i style="width:' + ((1 - pa) * 100).toFixed(1) + '%;background:#9db6d6"></i></div>' +
        '<table class="cmp"><tbody>' + cmp.map(function (c) {
          if (!c[1]) return '<tr><td>' + recCell(A) + '</td><td class="k">' + (unplayed(A) && unplayed(H) ? "Proj record" : "Record") + "</td><td>" + recCell(H) + "</td></tr>";
          var x = A[c[1]], y = H[c[1]], bx = x != null && y != null && c[2] * (x - y) < 0, by = x != null && y != null && c[2] * (y - x) < 0;
          return '<tr><td class="' + (bx ? "better" : "") + '">' + c[3](x) + '</td><td class="k">' + c[0] + '</td><td class="' + (by ? "better" : "") + '">' + c[3](y) + "</td></tr>";
        }).join("") + "</tbody></table>" +
        (r0 ? '<p class="meta">With ' + (swapped ? (pk.a || pk.h ? "these starters and lineups" : "these lineups") : "these starters") + ", <b>" + esc(A.name) + "</b> has a <b>" + odds(pa) + "</b> chance, compared with " + odds(s === "a" ? r0.hp : 1 - r0.hp) + " using team ratings alone.</p>" : "") +
        '<p class="meta">Projected margin ' + Math.abs(r.m).toFixed(1) + " " + UNITS + ". About two-thirds of games finish within " + Math.round(BB ? D.meta.sdRuns || 7 : D.meta.sigma) + " " + UNITS + " of the projected margin.</p>" +
        (r.rr != null ? '<p class="meta">Chance the game ends by run rule: <b>' + pct(r.rr) + "</b> (" + RUNRULE + ").</p>" : "");
    }
    (sp ? [ta, th, site, sp.a, sp.h, sp.d] : [ta, th, site]).forEach(function (el) { el.onchange = draw; });
    draw();
  }

  // ---------- baseball player stats (players.json from scripts/players.py) ----------
  var PL = null, PS = { who: "h", cls: "", qs: "", all: false, page: 0, sort: { h: "war", p: "war" }, dir: { h: -1, p: -1 } };
  var PTIPS = {
    war: "Estimated wins above replacement: how many more games the team won with this player than it would have with a typical sub. It counts hitting and steals, or pitching. It leaves out fielding and position, because schools rarely enter that data.",
    wrc: "wRC+: total hitting value per plate appearance, adjusted for the opponents faced. 100 = Colorado average, 150 = 50% better.",
    woba: "wOBA (weighted on-base average): like on-base percentage, but extra-base hits count for more, using run values measured from Colorado games. Not adjusted for opponents.",
    fip: "FIP: what a pitcher's ERA would look like from strikeouts, walks, hit batters and home runs alone, per 7 innings. Lower is better. Not adjusted for opponents.",
    fipm: "FIP−: the same idea adjusted for the opponents faced. 100 = Colorado average, 70 = 30% fewer runs. Lower is better.",
    era: "Earned runs allowed per 7 innings, as entered on MaxPreps.", whip: "Walks plus hits allowed per inning.",
    k: "Share of plate appearances that ended in a strikeout.", bb: "Share of plate appearances that ended in a walk."
  };
  function loadPlayers(then) {
    if (PL) return then();
    fetch(DATA + "players.json", { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : { h: [], p: [] }; }).catch(function () { return { h: [], p: [] }; }).then(function (d) {
      function n0(a, b) { return b ? a / b : null; }
      PL = {
        lg: d.lg,
        h: d.h.map(function (x) { return { n: x[1], t: x[2], g: x[3], pa: x[4], avg: n0(x[6], x[5]), obp: n0(x[6] + x[8], x[5] + x[8] + x[9]), slg: n0(x[7], x[5]), hr: x[10], k: x[11] / x[4], bb: x[16] / x[4], sb: x[12], woba: x[13], wrc: x[14], war: x[15] }; }),
        p: d.p.map(function (x) { return { n: x[1], t: x[2], g: x[3], gs: x[4], ip: x[5], k: x[10] / x[6], bb: x[8] / x[6], whip: n0(x[7] + x[8], x[5]), era: 7 * x[12] / x[5], fip: x[13], fipm: x[14], war: x[15] }; })
      };
      ["h", "p"].forEach(function (w) {
        PL[w] = PL[w].filter(function (x) { return T[x.t]; });
        PL[w].forEach(function (x) { x.team = T[x.t].name; x.cls = T[x.t].cls; x.q = w === "h" ? x.pa >= 2 * T[x.t].n : x.ip >= T[x.t].n; });   // enough playing time to compare
      });
      then();
    });
  }
  function f2(x) { return x == null ? "—" : x.toFixed(2); }
  function p1(x) { return (100 * x).toFixed(1) + "%"; }
  function whole(x) { return String(x); }
  function war1(x) { return Math.abs(x) < 0.05 ? "0.0" : f1(x); }
  var PCOLS = {       // [key, label, best direction, format, extra class]
    h: [["war", "WAR", -1, war1, "em"], ["wrc", "wRC+", -1, whole], ["woba", "wOBA", -1, avg3], ["g", "G", -1, whole, "sep"], ["pa", "PA", -1, whole], ["avg", "AVG", -1, avg3, "sep"], ["obp", "OBP", -1, avg3], ["slg", "SLG", -1, avg3], ["hr", "HR", -1, whole, "sep"], ["sb", "SB", -1, whole], ["bb", "BB%", -1, p1, "sep"], ["k", "K%", 1, p1]],
    p: [["war", "WAR", -1, war1, "em"], ["fipm", "FIP−", 1, whole], ["fip", "FIP", 1, f2], ["era", "ERA", 1, f2], ["g", "G", -1, whole, "sep"], ["gs", "GS", -1, whole], ["ip", "IP", -1, innings], ["k", "K%", -1, p1, "sep"], ["bb", "BB%", 1, p1], ["whip", "WHIP", 1, f2]]
  };
  function pHead(who, sort, dir) {
    return PCOLS[who].map(function (c) {
      var on = sort === c[0];
      return "<th" + (sort ? ' data-k="' + c[0] + '" data-d="' + c[2] + '"' : "") + ' class="' + (c[4] === "sep" ? "sep" : "") + (sort ? "" : " nosort") + (on ? " sorted" : "") + '">' + c[1] + (PTIPS[c[0]] ? '<span class="tip" tabindex="0" role="button" aria-label="What is ' + c[1] + '?" data-tip="' + esc(PTIPS[c[0]]) + '">i</span>' : "") + (on ? '<span class="arr">' + (dir === c[2] ? "▼" : "▲") + "</span>" : "") + "</th>";
    }).join("").replace(/>(wOBA|wRC\+)/g, '><span class="mc">$1</span>');
  }
  function pCells(who, x) {
    return PCOLS[who].map(function (c) { return '<td class="' + (c[4] === "em" ? "em " + (war1(x.war) === "0.0" ? "" : emCls(x.war)) : c[4] || "") + '">' + c[3](x[c[0]]) + "</td>"; }).join("");
  }
  function viewPlayers() {
    setTitle("Players");
    var p = q();
    if (!PL) { main.innerHTML = '<p class="loading">Loading player stats…</p>'; loadPlayers(function () { if (q().get("view") === "players") viewPlayers(); }); return; }
    PS.who = p.get("who") === "pitchers" ? "p" : "h";
    PS.cls = CLASSES.indexOf(p.get("class")) >= 0 ? p.get("class") : "";
    var any = PL.h.length || PL.p.length;
    main.innerHTML = '<p class="kicker">' + LABEL + " · " + esc(season()) + "</p><h1>Player stats</h1>" +
      '<p class="sub">Hitters and pitchers rated on what they did and who they faced. <a href="' + P + '/?view=method#players">How it works</a></p>' +
      (!any ? '<div class="note">Player stats appear once teams have entered enough box scores on MaxPreps.</div>' :
      '<div class="card"><div class="controls"><div class="seg" id="plWho"><button data-w="h">Hitters</button><button data-w="p">Pitchers</button></div>' +
      '<div class="seg" id="plCls"><button data-c="">All</button>' + CLASSES.map(function (c) { return '<button data-c="' + c + '">' + c + "</button>"; }).join("") + "</div>" +
      '<input type="search" id="plq" placeholder="Search players" aria-label="Search players or schools">' +
      '<label class="chk"><input type="checkbox" id="plAll"> <span id="plAllT"></span></label>' +
      '<span class="spacer"></span><span class="count" id="plCnt"></span></div>' +
      '<div class="tbl-wrap"><table id="pl"><thead></thead><tbody></tbody></table></div><div class="pager" id="plPg"></div></div>' +
      '<p class="meta" style="margin-top:10px">Stats are what each school entered on MaxPreps, so a player whose team skipped some box scores is short on games, innings and WAR. ERA and FIP are per 7 innings.</p>');
    if (!any) return;
    document.getElementById("plq").value = PS.qs; document.getElementById("plAll").checked = PS.all;
    function sync() { history.replaceState(null, "", P + "/?view=players" + (PS.who === "p" ? "&who=pitchers" : "") + (PS.cls ? "&class=" + PS.cls : "")); }
    document.getElementById("plWho").onclick = function (e) { var b = e.target.closest("button"); if (b) { PS.who = b.dataset.w; PS.page = 0; sync(); draw(); } };
    document.getElementById("plCls").onclick = function (e) { var b = e.target.closest("button"); if (b) { PS.cls = b.dataset.c; PS.page = 0; sync(); draw(); } };
    document.getElementById("plq").oninput = function (e) { PS.qs = e.target.value; PS.page = 0; draw(); };
    document.getElementById("plAll").onchange = function (e) { PS.all = e.target.checked; PS.page = 0; draw(); };
    draw();
    function draw() {
      var w = PS.who, k = PS.sort[w], dir = PS.dir[w], needle = PS.qs.trim().toLowerCase();
      Array.prototype.forEach.call(document.querySelectorAll("#plWho button"), function (b) { b.classList.toggle("on", b.dataset.w === w); });
      Array.prototype.forEach.call(document.querySelectorAll("#plCls button"), function (b) { b.classList.toggle("on", b.dataset.c === PS.cls); });
      document.getElementById("plAllT").textContent = w === "h" ? "Include part-time (under 2 PA per team game)" : "Include part-time (under 1 inning per team game)";
      var pool = PL[w].filter(function (x) { return (PS.all || x.q) && (!PS.cls || x.cls === PS.cls); });
      pool.sort(function (a, b) { var x = a[k], y = b[k]; if (x == null) return 1; if (y == null) return -1; return (typeof x === "string" ? dir * x.localeCompare(y) : dir * (x - y)) || b.war - a.war; });
      pool.forEach(function (x, i) { x.i = i + 1; });
      var rows = pool.filter(function (x) { return !needle || x.n.toLowerCase().indexOf(needle) >= 0 || x.team.toLowerCase().indexOf(needle) >= 0; });
      var pages = Math.max(1, Math.ceil(rows.length / PAGE)); PS.page = Math.min(PS.page, pages - 1);
      document.querySelector("#pl thead").innerHTML = '<tr><th class="nosort">#</th><th class="l nosort">Player</th>' + pHead(w, k, dir) + "</tr>";
      document.querySelector("#pl tbody").innerHTML = rows.slice(PS.page * PAGE, (PS.page + 1) * PAGE).map(function (x) {
        return "<tr><td>" + x.i + '</td><td class="l"><span class="team-cell">' + logo(T[x.t]) + '<span class="pl-n"><b>' + esc(x.n) + '</b><small><a href="' + P + "/?team=" + x.t + '" data-nav>' + esc(x.team) + "</a> ·&nbsp;" + x.cls + "</small></span></span></td>" + pCells(w, x) + "</tr>";
      }).join("") || '<tr><td colspan="14" class="l dim">No players match.</td></tr>';
      document.getElementById("plCnt").textContent = rows.length + (w === "h" ? " hitters" : " pitchers");
      document.getElementById("plPg").innerHTML = rows.length > PAGE ? "<span>" + (PS.page * PAGE + 1) + "–" + Math.min(rows.length, (PS.page + 1) * PAGE) + " of " + rows.length + '</span><span><button id="plPv"' + (PS.page ? "" : " disabled") + '>Previous</button> <button id="plNx"' + (PS.page < pages - 1 ? "" : " disabled") + ">Next</button></span>" : "";
      var pv = document.getElementById("plPv"), nx = document.getElementById("plNx");
      if (pv) pv.onclick = function () { PS.page--; draw(); };
      if (nx) nx.onclick = function () { PS.page++; draw(); };
      Array.prototype.forEach.call(document.querySelectorAll("#pl th[data-k]"), function (th) {
        th.onclick = function () { if (k === th.dataset.k) PS.dir[w] = -dir; else { PS.sort[w] = th.dataset.k; PS.dir[w] = +th.dataset.d; } PS.page = 0; draw(); };
      });
    }
  }
  function teamPlayers(id) {               // hitters and pitchers under a team's schedule
    loadPlayers(function () {
      var el = document.getElementById("teamPl"); if (!el || q().get("team") !== id) return;
      el.innerHTML = [["h", "Hitters"], ["p", "Pitchers"]].map(function (w) {
        var rows = PL[w[0]].filter(function (x) { return x.t === id; }).sort(function (a, b) { return b.war - a.war; });
        return !rows.length ? "" : "<h2>" + w[1] + '</h2><div class="card"><div class="tbl-wrap"><table class="tpl"><thead><tr><th class="l nosort">Player</th>' + pHead(w[0]) + "</tr></thead><tbody>" +
          rows.map(function (x) { return '<tr><td class="l">' + esc(x.n) + "</td>" + pCells(w[0], x) + "</tr>"; }).join("") + "</tbody></table></div></div>";
      }).join("") + (PL.h.some(function (x) { return x.t === id; }) ? '<p class="meta" style="margin-top:10px">Players with 10 or more plate appearances or batters faced, from the box scores entered on MaxPreps.</p>' : "");
    });
  }

  function viewMethodBaseball() {
    setTitle("Methodology");
    var m = D.meta, t = m.tune;
    main.innerHTML = '<div class="prose"><p class="kicker">Methodology</p><h1>How the ' + SPORT + ' ratings work</h1><p class="meta">' + (SB ? "Softball" : "Baseball") + ' model v' + esc(m.version) + " · " + esc(season()) + " season</p>" +
      "<h2>Run ratings</h2>" +
      "<p><b>ORtg</b> and <b>DRtg</b> estimate the runs a team would score and allow per game against an average Colorado team on a neutral field. <b>NetRtg</b> is the difference. DRtg covers pitching and fielding together.</p>" +
      "<p>The model uses final scores from " + m.ratedGames + " games" + (m.outsideGames ? ", including " + m.outsideGames + " against " + m.outsideTeams + " out-of-state or unclassified opponents, which are anchored to their own MaxPreps ratings" : "") + ". It solves for every team at once, so beating a strong opponent counts for more than beating a weak one.</p>" +
      "<h2>Blowouts, forfeits and ties</h2>" +
      "<p>High school " + SPORT + " has a lot of lopsided scores, so scores are rated on a square-root scale: the 12th run counts for much less than the 2nd. That predicted games better than using raw runs. Forfeits count in a team’s record but not in its rating. Ties are rated like any other score.</p>" +
      "<h2>Start of the season</h2>" +
      (SB || PAST ? "<p>Each team starts from last season’s final MaxPreps rating, rescaled to runs. " :
      "<p>Each team starts from two things: last season’s final MaxPreps rating, and how much the players who are back produced last season (their WAR per game). <b>Seniors from last year’s team don’t count.</b> Replaying the early weeks of 2023 to 2026, this picked 71% of season openers, compared with 69% using last season’s rating alone.</p>" +
      "<p>From late February through March, the site checks each team’s new MaxPreps roster every day. Once it’s posted, two more things count: the share of freshmen, because teams with more freshmen have usually finished lower, and transfers, who bring last season’s production to their new team. Too few players transfer each year to measure how well that works. A freshman has no high school stats, so a freshman who makes an impact shows up through game results. About 1 in 7 teams didn’t list enough class years or stats last season, so those start from last season’s rating only.</p><p>") +
      "The starting point fades out by " + fade() + " rated games. Teams with no rating last season start at the median of their class. Ranks are provisional (<span class=\"prov-tag\">P</span>) until a team has " + m.minGames + " rated games.</p>" +
      "<h2>Projections</h2>" +
      "<p>A projected score combines both teams’ ratings with home-field advantage, which is small: about a <b>" + Math.round(100 * ncdf(m.hca / m.sigma)) + "%</b> win chance between equal teams. Win chances use the projected margin and how far real results land from it (two-thirds of games finish within about " + Math.round(m.sdRuns || 7) + " runs).</p>" +
      (m.rr ? "<p><b>Run rule.</b> Colorado games end early at " + RUNRULE + ", and " + pct(m.rrShare) + " of projected games finished 10 or more runs apart. The matchup page shows that chance for any two teams, based on the projected margin and total runs. Final scores already include shortened games, so projected scores do too.</p>" : "") +
      "<h2>Starting pitchers</h2>" +
      "<p>Saved projections and the scoreboard use team ratings alone, because starters and lineups aren’t announced ahead of time. On the matchup page you can pick each team’s starter. A pitcher is rated on strikeouts, walks and hit batters per batter faced, adjusted for the lineups faced and compared with the rest of the same staff. Pitchers with few innings are pulled close to their team’s average. A better starter lowers the other team’s projected runs.</p>" +
      (SB ? "<p>In softball this matters less than in baseball, because the top pitcher throws about two-thirds of a team’s innings and is already built into its rating. Across 7,760 games from 2021 to 2026, knowing the starters raised correct picks from 82.8% to 83.3%. It usually moves a win chance by about 2 points, more when an ace sits out. MaxPreps rarely marks who started, so the number of starts is an estimate: the pitcher who threw the most pitches gets the start. CHSAA has no softball pitch counts or rest days, so the site doesn’t track them.</p>" :
      "<p>When this was tested on 1,221 games from April 15, 2026 on, knowing the starters raised correct picks from 77.5% to 78.5%. It usually moves a win chance by about 2 points, more when one team has a clear ace. MaxPreps rarely marks who started, so the number of starts is an estimate: the pitcher who threw the most pitches gets the start.</p>" +
      "<p>Rest follows the CHSAA varsity table (2023–24 bulletin): 86–110 pitches need 3 days, 61–85 need 2, 36–60 need 1, and 35 or fewer need none, with a day off after pitching two days in a row. Pitch counts are what schools entered on MaxPreps, so check with the team before relying on them.</p>") +
      "<h2>Lineups</h2>" +
      "<p>The matchup page also starts each team with its usual nine: the hitters with the most plate appearances over its last 10 games. Switch hitters in and out to see the effect. Each hitter is rated on hits, extra bases, walks and hit by pitches per plate appearance. Hitters with few plate appearances are pulled toward what players with that much playing time usually do, which for subs is well below the team’s average.</p>" +
      (SB ? "<p>Expect small changes. Across 7,462 games from 2021 to 2026, teams missing regulars did score less. Losing the best hitter to a sub costs about 0.8 runs a game, but knowing the lineups barely changed how often the favorite was right (82.7% to 82.8%). Batting order and fielding aren’t included.</p>" :
      "<p>Expect small changes. Across 7,489 games from 2022, 2023, 2025 and 2026, teams missing regulars did score less, but losing the best hitter to a sub costs only about 0.4 runs a game, and knowing the lineups barely changed how often the favorite was right (77.6% to 77.7%). Batting order and fielding aren’t included.</p>") +
      '<h2 id="players">Player stats</h2>' +
      "<p>The Players page uses the box scores schools enter on MaxPreps. The value of each play was measured from Colorado games, not borrowed from the major leagues. Compared with an out, a walk is worth about " + (SB ? "0.85" : "0.8") + " runs, a single 0.9, a double 1.2, a triple 1.5 and a home run 1.6.</p>" +
      "<p><b>wOBA</b> adds up those values per plate appearance on the scale of on-base percentage. <b>wRC+</b> puts it on a scale where 100 is the Colorado average, and adjusts for the teams a hitter faced.</p>" +
      "<p><b>FIP</b> looks only at strikeouts, walks, hit batters and home runs, scaled to look like an ERA. <b>FIP−</b> also adjusts for opponents, and lower is better. FIP is used because runs allowed depend heavily on the defense." + (SB ? "" : " Among pitchers on the same staff, first-half FIP said more about second-half runs allowed than first-half runs allowed did.") + "</p>" +
      "<p><b>WAR</b> is an estimate of the wins a player added over a typical sub. It counts hitting and stolen bases for hitters, and FIP for pitchers. A pitcher who also hits is listed in both tables, so add the two. It leaves out fielding, position and other baserunning, because schools rarely enter enough to measure them. A gap of a few tenths between two players doesn’t mean much. If a team skipped some box scores, its players’ WAR is too low.</p>" +
      "<h2>How accurate it is</h2>" +
      "<p>Each " + esc(season()) + " projection was made using only games played before that day." + (m.gradedAll ? " Across all " + m.gradedAll + " projected games the favorite won <b>" + pct(m.correctAll / m.gradedAll) + "</b>. When both teams had " + m.minGames + "+ rated games, it won " + pct(m.correct / m.graded) + " of " + m.graded + "." : "") + "</p>" +
      (t && SHOWN === LIVE ? "<p>The settings started from the ones that predicted 2022, 2023, 2025 and 2026 best. Every Monday, once enough games are in, the model replays this season day by day and switches only if other settings would have predicted clearly better.</p>" : t ? "<p>The model’s settings were chosen by replaying the season day by day and keeping what predicted best. Because they were picked on this same season, expect next season’s accuracy to be a little lower.</p>" : "") +
      (PAST ? "" : '<h2 id="bracket">Projected bracket</h2>' +
      "<p>The projected bracket is one likely version of the state bracket. Every game shows a projected score for that matchup, figured the same way as the scores on the Scoreboard and Matchups pages. A ★ marks a projected league champion, which earns an automatic spot. Only leagues with five or more teams get one. Seeds come from an estimate of the final CHSAA Rankings: each team’s margins over its full schedule, capped at 10 runs a game and adjusted for opponents, with games still to play filled in from the ratings.</p>" +
      "<p>" + (SB ? "All three classes" : "2A–5A") + " take 32 teams. The likeliest champion of each league with five or more teams gets in automatically, and the best seeds fill the rest. Seeds 1–8 host four-team regionals. " +
      (SB ? "The top two teams from each regional go to a 16-team, single-elimination state bracket, and are seeded again." : "The eight winners are seeded again for a double-elimination state tournament with two sides: seeds 1, 4, 5 and 8, and seeds 2, 3, 6 and 7. In 2A, second-round losers switch sides and the championship is one game. In 3A–5A the sides don’t cross, and the championship is best of three. Games 1, 2 and 3 of that series assume each team starts its three most-used pitchers, best one first, so the scores differ. Before a team has eight games of pitching stats, those are last season’s pitchers who are not seniors. A team without three gets typical starters. An unbeaten team has to lose twice in a semifinal, so its chance there is higher than for a single game.") + "</p>" +
      (SB ? "" : "<p>1A takes 16 teams: two from each district, or one if it has fewer than five teams, then the best of the rest. District champions get the top seeds, and the top four host. In the 1A bracket, a ★ marks a projected district champion.</p>") +
      "<p>Teams then move the way CHSAA’s committee moves them. " + (SB ? "If two teams are seeded back to back and the lower one won their head-to-head, they trade places. " : "") + "A team facing a league opponent in the first round swaps one spot with its closest-rated neighbor. The bottom eight seeds can also swap one spot to cut travel. CHSAA gives no formula for that, so the site makes the swap when it saves at least 275 miles of driving each way, based on the swaps the committee has made and passed on.</p>" +
      (SB ? "" : "<p>The 2A–5A state tournaments follow the CHSAA baseball committee’s 2027 brackets. The rest of the format is from the 2026 bulletin, and all of it will be checked when CHSAA posts the one for 2027. Tested on the 2026 season with games through May 12, it picked 118 of the 128 teams CHSAA chose in 2A–5A and 25 of the 32 hosts.</p>")) +
      "<h2>Data</h2>" +
      "<p>Schedules, scores, classes and leagues come from public MaxPreps pages. Missing or wrong scores should be fixed on MaxPreps by the school.</p></div>";
  }

  function viewMethod() {
    if (BB) return viewMethodBaseball();
    setTitle("Methodology");
    var m = D.meta;
    main.innerHTML = '<div class="prose"><p class="kicker">Methodology</p><h1>How the ratings work</h1><p class="meta">Model v' + esc(m.version) + " · " + fmtDate(m.asof, true) + " snapshot</p>" +
      "<h2>Efficiency ratings</h2>" +
      "<p><b>ORtg</b> and <b>DRtg</b> estimate the points a team would score and allow per game against an average Colorado team on a neutral floor. <b>NetRtg</b> is the difference: the expected margin against that average team.</p>" +
      "<p>Every final between two CHSAA-classified Colorado schools is used" + (m.outsideGames ? ", plus " + m.outsideGames + " games against " + m.outsideTeams + " out-of-state or unclassified opponents. Those opponents are anchored to their own MaxPreps rating (mapped onto this scale using how Colorado teams’ MaxPreps ratings line up with these ratings), so a road win in Kansas or Utah counts like any other game" : "") + ". The model solves for every team at once, so beating a strong opponent counts for more than beating a weak one, and a team’s numbers move when its past opponents keep winning or losing. Recent games get more weight than older ones, and lopsided results above " + Math.round(m.params ? m.params.blowout : 20) + " points are down-weighted so running up a score against a weak team doesn’t inflate a rating.</p>" +
      (m.eff ? "<p>Ratings are fit per 100 possessions and shown as points per game at an average pace (" + m.pace.toFixed(0) + " possessions), so a slow, efficient team isn’t underrated for scoring less. Possessions come from MaxPreps box scores (FGA − offensive rebounds + turnovers + 0.44 × FTA) for the " + m.possGames + " games where one is posted, and are estimated from the final score for the rest. Each team also gets a <b>tempo</b> rating, and projected scores use both teams’ tempo.</p>"
        : "<p>The ratings use final scores only" + (m.possGames ? ". Possession counts from posted box scores (" + m.possGames + " games) were tested and did not improve predictions yet, so ratings are per game" : "; ratings are per game rather than per 100 possessions") + ".</p>") +
      "<h2>Early-season prior</h2>" +
      "<p>Each team starts from last season’s final rating, rescaled to this model (currently ×" + m.priorSlope.toFixed(2) + "). Its weight falls as the team plays rated games and reaches zero at " + fade() + ". Teams without a rating last season start at the median of their class. Treat any rank as provisional until a team has " + m.minGames + " rated games (marked <span class=\"prov-tag\">P</span>).</p>" +
      "<h2>Game and record projections</h2>" +
      "<p>A projected score combines both teams’ ORtg and DRtg with home-court advantage (none at neutral sites), currently estimated at <b>" + (m.hca * (m.eff ? m.pace / 100 : 1)).toFixed(1) + " points</b>. The average team scores " + (m.eff ? (m.avgTotal / 2).toFixed(1) : m.mu.toFixed(1)) + " points a game" + (m.eff ? " (" + m.mu.toFixed(1) + " per 100 possessions)" : "") + ". Projected totals are pulled " + Math.round((1 - (m.totalShrink || 1)) * 100) + "% of the way toward that average, because extreme scoring projections overshoot in practice; this does not change the margin or win chance. " + "Win chances use the unrounded projected margin and the spread of past results around projections (standard deviation " + m.sigma.toFixed(1) + " points). When both projected scores round to the same number, the favorite gets an extra point.</p>" +
      "<p>Finals keep the last projection made before game day. Projections for games before the site launched were recomputed using only games played before each game day. " +
      (m.graded ? "When both teams had " + m.minGames + "+ rated games, the favorite won <b>" + m.correct + " of " + m.graded + "</b> (" + pct(m.correct / m.graded) + "). Across all " + m.gradedAll + " projected games, favorites won " + pct(m.correctAll / m.gradedAll) + "." : "") + "</p>" +
      "<p>Projected records combine completed results with the sum of win chances for remaining games against rated opponents.</p>" +
      "<h2>Team page statistics</h2>" +
      "<p>PPG and points allowed are raw per-game averages across all completed games. Strength of schedule (SOS) averages the NetRtg of opponents already played; the toughest schedule ranks first. The ORtg and DRtg columns under Strength of Schedule split that into the average offense and defense faced, and non-league SOS counts only opponents from outside the team’s league." + (PAST ? "" : " <b>Tempo</b> (AdjT) is possessions per game against an average-tempo opponent.") + " <b>Luck</b> is a team’s actual win rate minus the win rate its current ratings expect from the same games: lucky teams have usually won their close games, and tend to come back to earth. Home, away and neutral sites come from each team’s MaxPreps schedule: a game both teams list as “vs” (typically a tournament at a third school’s gym) is neutral and gets no home-court adjustment, while a tournament host keeps home court.</p>" +
      "<h2>Self-tuning</h2>" +
      (m.tune ? "<p>Once a week the model replays the season one day at a time, predicting each day’s games using only games played before it, and searches for the settings (how fast old games lose weight, how much blowouts are discounted, how long last season’s rating counts, how much small samples are shrunk, how firmly out-of-state opponents are anchored, and whether to rate per game or per possession) that would have predicted best. Win chances are calibrated on the same replay. Last tuned " + fmtDate(m.tune.tuned, true) + " on " + m.tune.metrics.games + " games (" + m.tune.tried + " settings tried): the tuned settings miss the final margin by " + m.tune.metrics.mae.toFixed(1) + " points on average, versus " + m.tune.default.mae.toFixed(1) + " for the original settings, and favorites won " + pct(m.tune.metrics.accuracy) + ".</p>" +
        "<p class=\"meta\">Current settings: recency half-life " + Math.round(m.params.half_life) + " days · blowout discount above " + Math.round(m.params.blowout) + " points · prior fades out at " + fade() + " games · win-chance spread " + m.sigma.toFixed(1) + " points.</p>"
        : "<p>Once enough games have been played, the model will tune its own settings weekly by replaying the season and keeping whatever would have predicted best.</p>") +
      '<h2 id="teamstats">Team stats</h2>' +
      "<p>The scouting report on each team’s page uses the box scores schools enter on MaxPreps. Offense comes from a team’s own box scores and defense from its opponents’. Rebound, block and non-steal turnover rates need both teams’ box scores from the same game. A box score is left out when its points are well off the final score, and a stat shows once a team has at least three games that recorded it.</p>" +
      "<p>These rates aren’t adjusted for opponents, so a team with an easy schedule can rank higher than it should. Some schools don’t enter box scores, which leaves gaps, and scorekeepers count assists, steals and blocks differently.</p>" +
      '<h2 id="tourney">State tournament outlook</h2>' +
      "<p>The State Tournament tab simulates the rest of the regular season and the CHSAA bracket thousands of times from the current ratings. Each remaining game is played out using its projected margin, plus a random error in each team’s rating for that simulation and game-to-game randomness. Together these match how far real results land from projections.</p>" +
      "<p>After each simulated season, outright league champions of leagues with five or more teams get an automatic berth, per the CHSAA basketball bulletin. The rest of each field is filled and seeded by an approximation of the <b>CHSAA Rankings</b>, which CHSAA uses to select and seed brackets starting this season. Those rankings run on the MaxPreps engine with margin of victory capped at 20, so the approximation is a schedule-adjusted margin rating over the full simulated season with margins capped at 20. Against the published CHSAA ratings it correlates at about 0.9.</p>" +
      "<p>Brackets follow CHSAA’s most recent published format. 6A and 5A have 40 teams: seeds 25–40 play in, and the higher seed hosts until the Great 8. 4A–1A have 32 teams in eight four-team regionals hosted by seeds 1–8. The Great 8 and later rounds are on neutral floors. A team with fewer than 15 games on its schedule is left out, since the bulletin requires 18 to qualify. The odds do not include CHSAA’s small seeding moves to avoid first-round league matchups; the projected bracket does. Once the real brackets are released, the odds should be read against them.</p>" +
      '<h2 id="bracket">Projected bracket</h2>' +
      "<p>The projected bracket is one likely version of each class’s bracket. Every game shows a projected score for that matchup, figured the same way as the scores on the Scoreboard and Matchups pages. A ★ marks a projected league champion, which earns an automatic spot. Only leagues with five or more teams get one. Automatic berths go to the likeliest outright champion of each league with five or more teams. The remaining spots go to the teams with the best average CHSAA Rankings approximation across the simulated seasons, and the same number sets the seeds.</p>" +
      "<p>Teams are then moved by the rules in CHSAA’s 2026–27 bulletin so league opponents don’t meet in the first round. A conflicted team swaps with the seed above or below it that has the closest rating, then the next closest. In 1A–4A, seeds 1–8 stay put, seeds 9–16 can move one spot and seeds 17–32 can move two. In 5A and 6A, only seeds 25–40 can move, by one spot. If no allowed swap works, the matchup stays.</p>" +
      "<p>The committee can also move 1A–4A seeds 17–32 to cut travel. CHSAA gives no formula, so the site copies what the committee has done: it made a swap of neighboring seeds that saved about 340 miles, and passed on ones that saved about 260 or less. The projection makes a one-spot swap when it saves at least 275 miles of driving each way, and a two-spot swap at 500. Distances are estimated from town to town. After the first round, the bracket advances the favorite in every game, which makes it the likeliest path and not a prediction that no upsets happen.</p>" +
      '<h2 id="compare">How COPom compares</h2>' +
      "<p>Starting December 15, 2026, every game between two Colorado teams is also predicted by the <a href=\"https://packardpowerrankings.com/\" target=\"_blank\" rel=\"noopener\">Packard Power Rankings</a>, a long-running Colorado computer ranking. Packard’s prediction is saved on game day before tip-off; COPom’s is its last projection before game day. Both are scored on the same finished games. (Massey Ratings can’t be collected automatically, so it isn’t included.)</p>" +
      '<div id="cmp"><p class="meta">Loading…</p></div>' +
      "<h2>Data</h2>" +
      "<p>Schedules, scores and CHSAA class and league assignments come from public MaxPreps scoreboards and standings. Games with no reported score are skipped. Missing or wrong scores should be fixed on MaxPreps by the school; corrections flow through on the next update.</p></div>";
    if (PAST) {                              // no bracket odds or Packard tracking for archived seasons
      ["teamstats", "tourney", "bracket", "compare"].forEach(function (id) {
        var el = document.getElementById(id);
        while (el) { var nx = el.nextElementSibling; el.remove(); el = nx && nx.tagName !== "H2" ? nx : null; }
      });
      return;
    }
    fillCompare();
  }

  function fillCompare() {
    var el = document.getElementById("cmp"); if (!el) return;
    fetch(DATA + "compare.json", { cache: "no-cache" }).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (c) {
      if (!document.body.contains(el)) return;
      if (!c.copom || !c.packard || c.copom.games < 1) { el.innerHTML = '<p class="meta">No finished games to compare yet. Results appear here once the first tracked games are final.</p>'; return; }
      function row(name, x) {
        return "<tr><td>" + name + "</td><td class=\"num\">" + x.correct + "/" + x.games + " (" + Math.round(100 * x.correct / x.games) + "%)</td><td class=\"num\">" + x.mae.toFixed(1) + "</td><td class=\"num\">" + x.brier.toFixed(3) + "</td></tr>";
      }
      el.innerHTML = '<div class="tbl-wrap"><table class="h2h"><thead><tr><th>Model</th><th class="num">Picks right</th><th class="num">Avg. miss</th><th class="num">Brier</th></tr></thead><tbody>' +
        row("COPom", c.copom) + row("Packard", c.packard) + "</tbody></table></div>" +
        '<p class="meta">' + c.copom.games + " games since " + fmtDate(c.since) + ". Picks right: the predicted favorite won (higher is better). Avg. miss: average points between the predicted and actual margin (lower is better). Brier: how accurate the win chances were (lower is better; 0.25 = coin flip).</p>";
    }).catch(function () { el.innerHTML = '<p class="meta">Comparison data not available yet.</p>'; });
  }

  // ---------- state tournament outlook ----------
  var TN = null, TS = { cls: "3A", qs: "", all: false, sort: "champ" };
  function tpct(p) {
    if (p == null || p <= 0) return "—";
    if (p >= 0.995) return ">99%";
    if (p < 0.001) return "<0.1%";
    return (p * 100).toFixed(p < 0.1 ? 1 : 0) + "%";
  }
  function heat(p) { return p > 0 ? ' style="background:rgba(35,74,125,' + (0.06 + 0.5 * Math.sqrt(p)).toFixed(3) + ");" + (p > 0.45 ? "color:#fff;" : "") + '"' : ""; }
  var TTIPS = {
    seed: "Average projected seed in the simulations where the team makes the field.",
    lg: "Chance to win its league outright. In a league of 5+ teams that earns an automatic berth.",
    field: "Chance to make the state bracket, through an automatic berth or the CHSAA Rankings.",
    top8: "Chance to be a top-8 seed, which hosts a four-team regional (first two rounds).",
    r16: "Chance to reach the round of 16.",
    g8: "Chance to reach the Great 8.",
    f4: "Chance to reach the Final 4.",
    final: "Chance to reach the state championship game.",
    champ: "Chance to win the state title."
  };
  function viewTournament() {
    setTitle("State Tournament");
    if (!TN) {
      main.innerHTML = '<p class="loading">Loading tournament outlook…</p>';
      fetch(DATA + "tourney.json", { cache: "no-cache" }).then(function (r) { return r.json(); }).then(function (d) { TN = d; viewTournament(); })
        .catch(function (e) { main.innerHTML = '<p class="empty">Could not load the tournament outlook. ' + esc(e.message) + "</p>"; });
      return;
    }
    var p = q();
    if (p.get("class") && TN.classes[p.get("class")]) TS.cls = p.get("class");
    if (BB || (p.get("show") === "bracket" && TN.classes[TS.cls].bracket)) { viewBracket(); return; }      // baseball and softball have a bracket, not odds
    main.innerHTML =
      '<p class="kicker">' + LABEL + ' · ' + esc(season()) + "</p>" +
      "<h1>State Tournament</h1>" +
      '<p class="sub">Each team’s path to a state title before the brackets are drawn.</p>' +
      '<div class="note"><b>Pre-draw outlook.</b> Ratings through ' + fmtDate(TN.asof, true) + ". " + TN.sims.toLocaleString() +
      " simulations of the rest of the regular season and the CHSAA bracket. Updated with every ratings refresh. <a href=\"" + P + "/?view=method#tourney\">How these odds are calculated</a></div>" +
      tnTabs("odds") +
      '<div class="card"><div class="controls">' +
      '<div class="seg" id="tnSeg">' + CLASSES.map(function (c) { return '<button data-c="' + c + '">' + c + "</button>"; }).join("") + "</div>" +
      '<input type="search" id="tnq" placeholder="Find a team" aria-label="Find a team">' +
      '<label class="chk"><input type="checkbox" id="tnAll"> Show long shots</label>' +
      '<span class="spacer"></span><span class="count" id="tnCnt"></span></div>' +
      '<div class="tbl-wrap"><table id="tn"><thead></thead><tbody></tbody></table></div></div>' +
      '<p class="meta" id="tnFoot" style="margin-top:10px"></p>';
    document.getElementById("tnq").value = TS.qs;
    document.getElementById("tnAll").checked = TS.all;
    document.getElementById("tnSeg").addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return; TS.cls = b.dataset.c;
      history.replaceState(null, "", P + "/?view=tournament&class=" + TS.cls); draw();
      var lk = document.getElementById("tnBr"); if (lk) lk.href = P + "/?view=tournament&show=bracket&class=" + TS.cls;
    });
    document.getElementById("tnq").addEventListener("input", function (e) { TS.qs = e.target.value; draw(); });
    document.getElementById("tnAll").addEventListener("change", function (e) { TS.all = e.target.checked; draw(); });
    function draw() {
      Array.prototype.forEach.call(document.querySelectorAll("#tnSeg button"), function (b) { b.classList.toggle("on", b.dataset.c === TS.cls); });
      var C = TN.classes[TS.cls], big = C.field === 40;
      var cols = [["seed", "Seed", "hide-sm"], ["lg", "League", "hide-sm"], ["field", "Field"], big ? ["r16", "Sweet 16", "hide-sm"] : ["top8", "Host", "hide-sm"],
        ["g8", "Great 8"], ["f4", "Final 4"], ["final", "Final", "hide-sm"], ["champ", "Champ"]];
      var needle = TS.qs.trim().toLowerCase();
      var rows = C.teams.filter(function (r) {
        var t = T[r.id]; if (!t) return false;
        if (needle) return t.name.toLowerCase().indexOf(needle) >= 0;
        return TS.all || r.field >= 0.01;
      });
      rows.sort(function (a, b) {
        var k = TS.sort;
        if (k === "seed") return (a.seed == null) - (b.seed == null) || a.seed - b.seed;
        return b[k] - a[k] || b.champ - a.champ || b.field - a.field;
      });
      document.querySelector("#tn thead").innerHTML = '<tr><th class="l nosort">Team</th><th class="nosort hide-sm">Rk</th>' + cols.map(function (c) {
        return '<th data-k="' + c[0] + '" class="' + (c[2] || "") + (TS.sort === c[0] ? " sorted" : "") + '">' + c[1] + '<span class="tip" tabindex="0" role="button" aria-label="What is ' + c[1] + '?" data-tip="' + esc(TTIPS[c[0]]) + '">i</span></th>';
      }).join("") + "</tr>";
      document.querySelector("#tn tbody").innerHTML = rows.map(function (r) {
        var t = T[r.id];
        return '<tr><td class="l"><span class="team-cell">' + logo(t) + teamLink(r.id) + (prov(t) ? '<span class="prov-tag" title="Fewer than ' + D.meta.minGames + ' rated games">P</span>' : "") + "</span></td>" +
          '<td class="hide-sm">' + t.crank + "</td>" +
          cols.map(function (c) {
            var v = r[c[0]];
            if (c[0] === "seed") return '<td class="hide-sm">' + (v == null ? "—" : v.toFixed(1)) + "</td>";
            return '<td class="' + (c[2] || "") + ' pc"' + (c[0] === "lg" ? "" : heat(v)) + ">" + tpct(v) + "</td>";
          }).join("") + "</tr>";
      }).join("") || '<tr><td colspan="10" class="empty">No teams match.</td></tr>';
      document.getElementById("tnCnt").textContent = rows.length + " of " + C.teams.length + " teams";
      Array.prototype.forEach.call(document.querySelectorAll("#tn th[data-k]"), function (th) {
        th.onclick = function () { TS.sort = th.dataset.k; draw(); };
      });
      document.getElementById("tnFoot").innerHTML = "Class " + TS.cls + ": " + C.field + "-team bracket" +
        (big ? " (seeds 25–40 play in; higher seed hosts until the Great 8)" : " (eight four-team regionals hosted by seeds 1–8, then the Great 8)") +
        ". Automatic berths go to outright champions of leagues with 5+ teams. Rk = current " + TS.cls + " rank. Teams under 1% to make the field are hidden unless you tick “Show long shots.”";
    }
    draw();
  }

  function tnTabs(on) {
    if (!TN.classes[TS.cls].bracket) return "";
    return '<div class="tn-tabs"><a href="' + P + "/?view=tournament&class=" + TS.cls + '"' + (on === "odds" ? ' class="on" aria-current="page"' : "") + ">Odds</a>" +
      '<a id="tnBr" href="' + P + "/?view=tournament&show=bracket&class=" + TS.cls + '"' + (on === "bracket" ? ' class="on" aria-current="page"' : "") + ">Projected bracket</a></div>";
  }
  // One projected bracket per class, drawn top to bottom like CHSAA's. Basketball's comes from scripts/tourney.py;
  // baseball and softball (scripts/bracket.py) split into regionals and a separate state tournament.
  function viewBracket() {
    var C = TN.classes[TS.cls], B = C && C.bracket;
    setTitle("Projected " + TS.cls + " Bracket");
    var seg = '<div class="seg" id="bkSeg">' + CLASSES.map(function (c) { return '<button data-c="' + c + '"' + (c === TS.cls ? ' class="on"' : "") + ">" + c + "</button>"; }).join("") + "</div>";
    function wire() {
      document.getElementById("bkSeg").addEventListener("click", function (e) {
        var b = e.target.closest("button"); if (!b) return; TS.cls = b.dataset.c;
        history.replaceState(null, "", P + "/?view=tournament&show=bracket&class=" + TS.cls); genderLinks(); viewBracket();
      });
    }
    var head = '<p class="kicker">' + LABEL + " · " + esc(season()) + "</p><h1>Projected " + TS.cls + " Bracket</h1>";
    if (!B) {
      main.innerHTML = head + '<div class="card"><div class="controls">' + seg + '</div><p class="empty">The ' + TS.cls + " projection is off because CHSAA has set the real bracket.</p></div>"; wire(); return;
    }
    var big = C.field === 40, autos = {}, one = BB && C.field === 16;
    B.auto.forEach(function (id) { autos[id] = 1; });
    function nm(id) { return T[id] ? teamLink(id) : "Unknown"; }
    function main_(seed) { return B.line[seed - 1]; }
    function side(g, seed, idOf, more) {                            // one team's line in a game; the favorite is bold with its chance, then the projected score
      var id = idOf(seed), t = T[id], win = g[2] === seed;
      return '<div class="bk-t' + (win ? " w" : "") + '"><span class="sd">' + seed + "</span>" + (t ? logo(t) : "") + '<span class="nm' + (t && t.name.length > 21 ? " long" : "") + '">' + nm(id) + "</span>" +
        (autos[id] ? '<span class="au" title="Projected ' + (one ? "district" : "league") + ' champion">★</span>' : "") + (win ? '<span class="pr">' + Math.min(99, Math.round(100 * g[3])) + "%</span>" : "") + (more || [g.slice(4)]).map(function (x) { var v = x[seed === g[0] ? 0 : 1]; return v == null ? "" : '<span class="sc">' + v + "</span>"; }).join("") + "</div>";
    }
    function box(g, idOf, cap, more) {         // more = a series: [[score, score]] for each game shown
       return '<div class="bk-g">' + (cap ? '<div class="cap">' + cap + "</div>" : "") + side(g, g[0], idOf, more) + side(g, g[1], idOf, more) + "</div>";
    }
    function tree(rounds, names, idOf, cap, champ) {          // columns left to right; champ = heading of a last column with the winner
      return rounds.map(function (gs, k) {
        return '<div class="bk-c' + (k === rounds.length - 1 ? champ ? " last" : " end" : "") + '"><h3>' + names[k] + '</h3><div class="bk-l">' + gs.map(function (g, j) {
          return '<div class="bk-s">' + box(g, idOf, cap ? cap(k, j, g) : "") + "</div>"; }).join("") + "</div></div>";
      }).join("") + (champ ? (function () {
        var id = idOf(rounds[rounds.length - 1][0][2]);
        return '<div class="bk-c ch"><h3>' + champ + '</h3><div class="bk-l"><div class="bk-s"><div class="bk-w">' + (T[id] ? logo(T[id]) : "") + "<b>" + nm(id) + "</b></div></div></div></div>";
      })() : "");
    }
    function wrap(inner, label, cls) { return '<div class="bk-wrap" tabindex="0" role="region" aria-label="' + label + '"><div class="bk' + (cls || "") + '">' + inner + "</div></div>"; }
    function name(id) { return T[id] ? esc(T[id].name) : ""; }
    // baseball 2A-5A: double elimination laid out like CHSAA's sheet. Each side's elimination games run underneath and
    // rejoin at the semifinal. Boxes sit at fixed spots so the connecting lines can be drawn straight from their centers.
    // Best-of-3 final: Games 1 and 2, and Game 3 only when the projection splits the first two. Otherwise it goes in the note.
    function series(F, idOf) {
      var G = F.games || [F.final.slice(4), F.final.slice(4), F.final.slice(4)], fav = F.final[2] === F.final[0] ? 0 : 1;
      function won(x) { return x[0] > x[1] ? 0 : 1; }
      var three = won(G[0]) !== won(G[1]), g3 = won(G[2]);
      return '<div class="g3">' + (three ? [1, 2, 3] : [1, 2]).map(function (k) { return "<span>Gm " + k + "</span>"; }).join("") + "</div>" + box(F.final, idOf, "", three ? G : G.slice(0, 2)) +
        "<p>" + name(idOf(F.final[fav])) + " projected to win in " + (three ? 3 : 2) + ". " + (F.g3 != null ? Math.round(100 * F.g3) + "% chance of a Game 3" : "") +
        (three ? "" : " (projected " + G[2][g3] + "–" + G[2][1 - g3] + " " + name(idOf(F.final[g3])) + ")") + ". The win % is for the series.</p>";
    }
    function doubleElim(S) {
      var D2 = S.de, id = function (n) { return S.line[n]; }, W = 208, GAP = 25, FW = S.de.series ? 270 : 208, TOP = 26, SIDE = 262, inner = "", d = "";
      function X(c) { return c * (W + GAP) + (c > 4 ? FW - W : 0); }
      function put(c, y, html, w) { inner += '<div class="de-b" style="left:' + X(c) + "px;top:" + y + "px;width:" + (w || W) + 'px">' + html + "</div>"; }
      function join(c1, y1, c2, y2) { d += "M" + (X(c1) + (c1 === 4 ? FW : W)) + " " + y1 + "H" + (X(c2) - GAP / 2) + "V" + y2 + "H" + X(c2); }
      ["First round", "Second round", "Elimination", "Semifinals", D2.series ? "Best-of-3 final" : "Championship", "Champion"].forEach(function (h, c) { inner += '<h3 style="left:' + X(c) + 'px">' + h + "</h3>"; });
      D2.halves.forEach(function (h, k) {
        var o = TOP + k * SIDE, y1 = o + 52, y2 = o + 136, yw = o + 94, ye = o + 204, ys = o + 149;
        var other = h.semi[0] === h.unbeaten ? h.semi[1] : h.semi[0];
        put(0, y1, box(h.first[0], id, "Side " + (k + 1))); put(0, y2, box(h.first[1], id));
        put(1, yw, box(h.second, id)); put(1, ye, box(h.elim1, id, "First-round losers"));
        put(2, ye, box(h.elim2, id, D2.cross ? "Side " + (2 - k) + " second-round loser joins" : "Second-round loser joins"));
        put(3, ys, box(h.semi, id) + '<p>' + name(id(h.unbeaten)) + " needs one win, " + name(id(other)) + " needs two. Score is for one game.</p>");
        join(0, y1, 1, yw); join(0, y2, 1, yw); join(1, ye, 2, ye); join(1, yw, 3, ys); join(2, ye, 3, ys);
        join(3, ys, 4, TOP + 149 + SIDE / 2);
      });
      var yf = TOP + 149 + SIDE / 2, c = id(D2.final[2]), H = TOP + SIDE + 244;
      put(4, yf, D2.series ? series(D2, id) : box(D2.final, id), FW); join(4, yf, 5, yf);
      put(5, yf, '<div class="bk-w">' + (T[c] ? logo(T[c]) : "") + "<b>" + nm(c) + "</b></div>", 134);
      return '<h2 class="bk-h">State tournament <span>8 teams, double elimination, seeded again. ' + (D2.cross ? "Second-round losers switch sides." : "The two sides don’t cross.") + "</span></h2>" +
        '<div class="bk-wrap" tabindex="0" role="region" aria-label="Projected state tournament"><div class="de" style="width:' + (X(5) + 134) + "px;height:" + H + 'px"><svg width="' + X(5) + '" height="' + H + '" aria-hidden="true"><path d="' + d + '"/></svg>' + inner + "</div></div>";
    }
    var body = "";
    if (BB) {
      var pods = B.rounds[1].map(function (f, k) { return { f: f, gs: [B.rounds[0][2 * k], B.rounds[0][2 * k + 1]], host: B.rounds[0][2 * k][0] }; });
      pods.sort(function (a, b) { return a.host - b.host; });
      body = '<h2 class="bk-h">Regionals</h2><div class="bk-pods">' + pods.map(function (x) {
        return '<div class="bk-pod"><h3>Region ' + x.host + ' <span>at ' + name(main_(x.host)) + "</span></h3>" + wrap(tree([x.gs, [x.f]], ["First round", "Regional final"], main_), "Region " + x.host) + "</div>"; }).join("") + "</div>";
      var S = B.state, dbl = S.form === "double", nR = S.rounds.length;
      if (S.de) body += doubleElim(S);
      else body += '<h2 class="bk-h">State tournament <span>' + (dbl ? "8 teams, double elimination. Only the winners’ side is shown." : one ? "the four regional winners, at All Star Park" : "16 teams, two from each regional") + "</span></h2>" +
        wrap(tree(S.rounds, dbl ? ["First round", "Second round", "Winners’ final"] : ["First round", "Quarterfinals", "Semifinals", "Final"].slice(4 - nR), function (n) { return S.line[n]; }, null, "Favorite"), "Projected state tournament");
    } else {
      var names = big ? ["Second round", "Sweet 16", "Great 8", "Final 4", "Final"] : ["Regional first round", "Regional final", "Great 8", "Final 4", "Final"], cols = "";
      if (big) {                                              // play-in games line up with the seed they feed (1-8)
        var by = {}; B.playin.forEach(function (g) { by[g[2]] = g; });
        cols = '<div class="bk-c pi"><h3>First round</h3><div class="bk-l">' + B.rounds[0].map(function (g) {
          return '<div class="bk-s">' + (by[g[1]] ? box(by[g[1]], main_) : "") + "</div>"; }).join("") + "</div></div>";
      }
      body = wrap(cols + tree(B.rounds, names, main_, function (k, j, g) { return !big && k === 0 && j % 2 === 0 ? "At " + name(main_(g[0])) : ""; }, "Champion"), "Projected bracket", big ? " big" : "");
    }
    function sw(m, why) { return "<li>" + nm(m[0]) + " moved from the " + m[1] + " seed to the " + m[2] + " seed, trading places with " + nm(m[3]) + ", " + why + "</li>"; }
    var notes = (B.h2h || []).map(function (m) { return sw(m, "because it won their head-to-head."); })
      .concat(B.moves.map(function (m) { return sw(m, "to avoid playing " + (one ? "district" : "league") + " opponent " + nm(m[4]) + " in the first round."); }))
      .concat((B.travel || []).map(function (m) { return sw(m, "for travel. It saves about " + m[4] + " miles of driving each way."); }));
    (B.left || []).forEach(function (x) {
      notes.push("<li>" + nm(main_(x[0])) + " and " + nm(main_(x[1])) + " are in the same " + (one ? "district" : "league") + ", but no swap the rules allow would separate them.</li>"); });
    B.short.forEach(function (x) { notes.push("<li>" + nm(x[0]) + " has only " + x[1] + " games on its MaxPreps schedule. Teams need " + (B.need || TN.minGames) + " to qualify.</li>"); });
    var R = TN.replay;
    main.innerHTML = head +
      '<p class="sub">' + (R ? "How the bracket looked to COPom right before CHSAA released the real one." : "How the " + C.field + "-team state bracket could look when the regular season ends.") + "</p>" +
      '<div class="note">' + (R ? "<b>This season is over, so this is a look back.</b> It uses only games through " + fmtDate(TN.asof, true) + ". CHSAA’s real brackets had " + R.field[0] + " of these " + R.field[1] + " teams, and " + R.hosts[0] + " of these " + R.hosts[1] + " regional hosts. A live projection starts with next season."
        : "<b>Projection, not an official bracket.</b> Ratings through " + fmtDate(TN.asof, true) + ". Updated with every ratings refresh." + (B.posted === false ? " Many schools haven’t posted full schedules yet, so expect this to move a lot." : "")) +
      ' <a href="' + P + '/?view=method#bracket">How it is built</a></div>' +
      (BB ? "" : tnTabs("bracket")) +
      '<div class="card bk-card"><div class="controls">' + seg + '<span class="spacer"></span><span class="count">% = chance the favorite wins · right = projected score</span></div>' +
      '<p class="bk-key"><b>★</b> = projected ' + (one ? "district champion, which earns an automatic spot in the bracket and one of the top seeds." : "league champion, which earns an automatic spot in the bracket. Only leagues with five or more teams get one.") + "</p>" + body + "</div>" +
      (notes.length ? "<h2>Seeding notes</h2><ul class='bk-n'>" + notes.join("") + "</ul>" : "") +
      (B.out.length ? "<h2>First teams out</h2><p>" + B.out.map(nm).join(", ") + "</p>" : "");
    wire();
  }

  // Sport tabs + nav links point at this section; the switch keeps the current view
  (function () {
    Array.prototype.forEach.call(document.querySelectorAll(".nav a, .brand, .foot a"), function (a) {
      a.setAttribute("href", P + a.getAttribute("href"));
    });
    var fg = document.getElementById("footGender"); if (fg) fg.textContent = LABEL.toLowerCase();
    var tl = document.querySelector('.nav a[data-view="tournament"]'); if (tl && (PAST || SHOWN === "2025-26")) tl.remove();   // past seasons have no bracket
    var pn = document.querySelector('.nav a[data-view="players"]'); if (!BB && pn) pn.remove();
    var sel = document.getElementById("season");
    if (sel && SEASONS[SECT].length > 1) {
      sel.innerHTML = SEASONS[SECT].map(function (s) { return '<option value="' + s + '">' + seasonLabel(SECT, s) + "</option>"; }).join("");
      sel.value = PAST || SEASONS[SECT][0]; sel.hidden = false;
      sel.onchange = function () {           // same page in the other season; a date belongs to one season only
        var p = q(), keep = new URLSearchParams();
        ["view", "team", "class", "rank", "a", "h", "site", "who"].forEach(function (k) { if (p.get(k) && !(p.get("view") === "tournament" && sel.selectedIndex)) keep.set(k, p.get(k)); });
        location.href = base(SECT, sel.value) + "/" + (keep.toString() ? "?" + keep.toString() : "");
      };
    }
    var cur = document.querySelector('.gsw a[data-g="' + SECT + '"]');
    if (cur) { cur.classList.add("on"); cur.setAttribute("aria-current", "page"); }
  })();
  function genderLinks() {
    var p = q();
    function qs(g) {                        // dates only carry between boys and girls (same season); classes only where that sport has them
      var keep = new URLSearchParams(), hoops = g === "boys" || g === "girls", cl = g === "softball" ? ["5A", "4A", "3A"] : g === "baseball" ? ["5A", "4A", "3A", "2A", "1A"] : null;
      ["view", "show", "class", "rank", "date"].forEach(function (k) {
        var v = p.get(k); if (!v) return;
        if (k === "date" && (BB || !hoops)) return;
        if (k === "class" && cl && cl.indexOf(v) < 0) return;
        if (k === "view" && hoops && v === "players") return;
        keep.set(k, v);
      });
      return keep.toString() ? "?" + keep.toString() : "";
    }
    Array.prototype.forEach.call(document.querySelectorAll(".gsw a"), function (a) {
      var g = a.dataset.g; a.setAttribute("href", base(g, BB || g === "baseball" || g === "softball" ? "" : PAST) + "/" + qs(g));
    });
  }

  function route() {
    var p = q(), v = p.get("view") || (p.get("team") ? "team" : p.get("game") ? "game" : "rankings");
    genderLinks();
    Array.prototype.forEach.call(document.querySelectorAll(".nav a"), function (a) { a.classList.toggle("on", a.dataset.view === v); });
    if (v === "team") viewTeam(p.get("team"));
    else if (v === "game") viewGame(p.get("game"));
    else if (v === "scoreboard") viewScoreboard();
    else if (v === "matchups") viewMatchups();
    else if (v === "method") viewMethod();
    else if (v === "players" && BB) viewPlayers();
    else if (v === "tournament" && !PAST) viewTournament();
    else viewRankings();
    if (location.hash) { var el = document.getElementById(location.hash.slice(1)); if (el) el.scrollIntoView(); }
  }

  fetch(DATA + "data.json", { cache: "no-cache" }).then(function (r) { return r.json(); }).then(function (d) {
    D = d;
    D.teams.forEach(function (t) { T[t.id] = t; });
    byRank = D.teams.slice().sort(function (a, b) { return a.rank - b.rank; });
    route();
  }).catch(function (e) { main.innerHTML = '<p class="empty">Could not load ratings data. ' + esc(e.message) + "</p>"; });
})();
