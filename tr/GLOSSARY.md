# Translation glossary and style (EN / FR)

Source of truth for names and recurring terms. Add a line here when a batch fixes a new
name, so later batches reuse it.

## The world in one paragraph

On a planet where everything is settled by baseball ("planet baseball", 惑星野球), the
Dark Baseball Army (暗黒野球軍) is conquering town after town with monsters. Shoma Tendo
inherits the Mark (証) of a Holy Player (聖選手) from his father Dantetsu Tendo, killed
by the Army, and gathers a team with the other Marks' heirs. Matches are the fights.
The Owen Tribe (オーエン族, a pun on 応援 "cheering") are natives who love watching
games, turn any spot into a ballpark and pay prize money for wins.

## Format rules (map messages, tr/1x_maps_*.tsv)

- One line per message: `id<TAB>EN<TAB>FR`. Keep every control code of the JP message,
  in the same order: `{10:57}`, `{13:1F}`, `{14:23}`… (speaker/portrait codes).
- A control code that starts a JP page must start a page in the translation: put
  `{FE}` right before it, as the JP does. If the JP has `{FD}` right before it, keep
  `{FD}` there. End the message with `{FE}` when the JP does.
- Do not copy the JP line breaks or mid-speech page breaks. Write the speech as running
  text; the tool wraps it into 28-character lines, 3 lines per page. Use `{FE}` inside a
  speech only for a deliberate pause or beat (e.g. after "..."), `{FD}` only to force a
  line break (e.g. a letter's signature line).
- Characters: A–Z a–z 0–9 space `. , ! ? ' " - : ; ( ) / & + % * ~ … ’ « » # = < > ☆`
  and `à â ä ç é è ê ë î ï ô ö ù û ü œ À Â Ç É È Ê Î Ô Œ`. No other characters (no
  em dash, no curly double quotes in EN, no ã/ñ). French uses « » with spaces inside
  and a space before `? ! : ;`.
- Each bank has a byte budget (check_tsv.py prints it). 1 byte ≈ 1 Latin character.
  When a bank is OVER, tighten the wording of that bank's messages.
- Check: `.venv/bin/python tools/check_tsv.py work/strings.json tr/FILE.tsv` → `problems: 0`.

## Style

- Keep the meaning and intent of every line; adapt idioms and jokes so they work in the
  target language. No added content, no dropped content.
- EN: natural, lively game English. FR: natural French; young characters and friends
  use « tu », strangers and elders get « vous » when the JP is polite (です/ます, 様).
- Speech colour: Owen Tribe (`{10:54}`, Kansai dialect) → EN folksy drawl ("ya", "ain't",
  "pardner"); FR parler méridional (« té », « pitchoun », « peuchère », « hein »).
  Old men using わし/じゃ → slightly old-fashioned speech. Gruff villains → rough speech.
  Apache Tribe (片言) → short clipped sentences, no broken grammar caricature.
- Sound effects and screams: adapt (「キャアーーッ！！」 → "Kyaaaah!!" / « Kyaaah !! »).
- Shoma's speaker code is `{10:01}`; the Prez `{13:1F}`; Widehill `{14:23}`; Daigo
  `{10:04}`; Phantom `{10:08}`; Owen Tribe `{10:54}`; `{10:57}` = no portrait (townsfolk,
  system messages such as "Got X!").
- System messages: "Got a manga!" / « Vous obtenez un manga ! »; "Shoma learned a new
  skill!" / « Shoma apprend une nouvelle technique ! ».

## People

| JP | EN | FR | note |
|---|---|---|---|
| 天堂翔馬 / 翔馬 | Shoma Tendo / Shoma | Shoma Tendo / Shoma | hero, `{10:01}` |
| 委員長 | the Prez ("Prez" when addressed) | la Déléguée | class president, travels with Shoma, `{13:1F}` |
| 奈津美 | Natsumi | Natsumi | the Prez's real name (revealed late) |
| 天堂弾鉄 / 弾鉄 | Dantetsu Tendo | Dantetsu Tendo | Shoma's father, Holy Player |
| ワイドヒル(監督/様) | Coach Widehill / Master Widehill | l'entraîneur Widehill / maître Widehill | `{14:23}` |
| 大監督 | the Grand Coach | le Grand Entraîneur | |
| アップリバー(監督) | Coach Upriver | l'entraîneur Upriver | |
| グランビレッジ(監督) | Coach Granvillage | l'entraîneur Granvillage | |
| 地堂伸 / 伸 | Shin Jido / Shin | Shin Jido / Shin | |
| 地堂総介 | Sosuke Jido | Sosuke Jido | Shin's father, Holy Player |
| 大岩大吾 / 大吾 | Daigo Oiwa / Daigo | Daigo Oiwa / Daigo | catcher, `{10:04}` |
| ベン山田 | Ben Yamada | Ben Yamada | late Holy catcher |
| 尾栗栓 | Sen Oguri | Sen Oguri | late Holy Player, speedster |
| ロディ東森 | Roddy Higashimori | Roddy Higashimori | late Holy Player |
| ジュリアーノ | Giuliano | Giuliano | Roddy's son, slugger |
| アニー | Annie | Annie | Roddy's daughter |
| ドラグーン | Dragoon (Sheriff Dragoon) | Dragoon (le shérif Dragoon) | |
| モーガン / バージル | Morgan / Virgil | Morgan / Virgil | Dragoon's sons |
| ファントム(ダンディ) | Phantom (Phantom Dandy) | Phantom (Phantom Dandy) | gentleman thief, `{10:08}` |
| コルト警部 | Inspector Colt | l'inspecteur Colt | |
| ベイブル | Babel | Babel | retired star player |
| グローバー | Glover (Captain Glover) | Glover (le capitaine Glover) | |
| 山本一也 / 山本 | Kazuya Yamamoto / Yamamoto | Kazuya Yamamoto / Yamamoto | |
| ラーク | Lark | Lark | magic-pitch genius |
| ジェニー | Jenny | Jenny | |
| バッテンボー | Chief Battenbo | le chef Battenbo | Apache chief |
| カーク・マイルド | Kirk Mild | Kirk Mild | Holy Player |
| ゲイルマン | Gailman | Gailman | cyborg player |
| ライゼル | Reisel | Reisel | founder of the Dark Baseball cult |
| クィーン・ネメシス | Queen Nemesis | la reine Nemesis | |
| ウラノス | Uranus | Uranus | |
| サディ / 礼二 | Sadie / Reiji | Sadie / Reiji | |
| 水戸 | Mito | Mito | Daigo calls him 先生 |
| 三原山沙織 / 沙織 | Saori Miharayama / Saori | Saori Miharayama / Saori | |
| 女神ジーナ | the goddess Gina | la déesse Gina | |
| セーブ娘 | the Save Girl | la fille des sauvegardes | |
| アキコ | Akiko | Akiko | |
| ジェニー海堂 | Jenny Kaido | Jenny Kaido | |
| 海堂礼二 | Reiji Kaido | Reiji Kaido | Sadie's real name, `{10:40}` |
| 霧幻のシェーラ | Shela of the Mist | Shela des Brumes | Army assassin, `{13:36}` |
| オールドリーフ(大神官) | High Priest Oldleaf | le grand prêtre Oldleaf | rough Tokyo talk (EN gruff old-timer, FR Paris slang), `{14:4E}` |
| ブルーファーム | Blue Farm, the Grand Cheer Captain | Blue Farm, le Grand Capo | Owen leader (大団長) |
| レッドロード | Red Road, Guard Captain | Red Road, capitaine de la Garde | Owen (親衛隊長), `{10:3E}` |
| ゴメェスデパンチョォス | Gomez de Panchos | Gomez de Panchos | fake Spanish accent ("muy" / « mouy ») |
| ブロッケン / アーロン / ギガントアーロン | Brocken / Aaron / Gigant Aaron | same | |
| ベースボーグアルティメット | Baseborg Ultimate | Baseborg Ultimate | |
| スラッガートロル | the Slugger Troll | le Troll Cogneur | `{10:2C}` |
| エンドウ | Endo | Endo | staff cameo, same lines in several banks |
| ジョン・シルバー | John Silver | John Silver | |
| おばば様 | Granny | Grand-Mère | Apache healer |
| 長老 / 大長老 | the Elder / the Grand Elder | l'Ancien / le Grand Ancien | Garman |

## Terms

| JP | EN | FR |
|---|---|---|
| 暗黒野球軍 | the Dark Baseball Army | l'Armée du Baseball Noir |
| 暗黒野球 | Dark Baseball | le Baseball Noir |
| 暗黒野球教 | the Dark Baseball cult | le culte du Baseball Noir |
| 聖選手 | Holy Player | Joueur Sacré |
| 聖捕手 / 聖投手 | Holy Catcher / Holy Pitcher | Receveur Sacré / Lanceur Sacré |
| 証 | Mark | Marque |
| アザ | birthmark | tache de naissance |
| 紋章 / 紋章の扉 | crest / crest door | blason / porte à blason |
| 聖球 | Holy Ball | Balle Sacrée |
| 魔球 / 魔球使い | magic pitch / magic pitcher | lancer magique / lanceur magique |
| 惑星野球 | planet baseball | le baseball planétaire |
| ダークベースボーラー | Dark Baseballer | Baseballeur Noir |
| オーエン族 | the Owen Tribe | la tribu Owen |
| アパッチ族 | the Apache Tribe | la tribu Apache |
| ガーマン族 | the Garman Tribe | la tribu Garman |
| ファクトリー | Factory (e.g. the Lake Factory) | Usine (ex. l'Usine du Lac) |
| カオスの海 | the Sea of Chaos | la mer du Chaos |
| 野球ロボット | baseball robot | robot de baseball |
| 監督 | coach | entraîneur |
| 選手 | player / ballplayer | joueur |
| 宿屋 | inn | auberge |
| 試合 | game / match | match |
| ワザ / 技 | skill | technique |
| 賞金 | prize money | prime |
| モンスター | monster | monstre |
| セーブ | save | sauvegarde |
| ベースボーラー (god) | the Baseballer | le Baseballeur | one of two gods, with the Dark Baseballer |
| 霊球界 | the Spirit Ball Realm | le Royaume des Esprits du Baseball |
| 聖打 | Holy Swing | frappe sacrée |
| 聖打/魔打, 聖球/魔球 (battle menu, 4 letters) | Holy / Dark | Béni / Noir |
| ブレスフォース | Bless Force | Bless Force |
| 先駆者 | the Pioneers | les Pionniers |
| トライデント | the Trident (the three legendary bats) | le Trident |
| ジャストミート | the Just Meet (an event; never defined) | le Just Meet |
| 魔球導師 | magic-pitch master | maître des lancers magiques |
| 親衛隊 | the Guard | la Garde |
| 警察野球 | Police Baseball | le Baseball de la Police |
| 暗黒野球獣人軍団 | the Dark Baseball Beastman Corps | le Corps des Hommes-Bêtes du Baseball Noir |
| セイントキャッチャー / セイントランナー / セイントマネージャー | Saint Catcher / Saint Runner / Saint Manager | Saint Receveur / Saint Runner / Sainte Manager |
| ボール (money) | Balls | balles |
| チョンワ | Chonwa (Owen greeting) | Chonwa |
| ＯＢ (Owen) | the OBs ("Old Boys") | les OB |
| 熱血 | hot blood / fire (by context) | sang chaud / flamme |
| ガーマンの試練 | the Garman Trial | l'épreuve des Garman |
| 清らかな乙女 | pure maiden | jeune fille pure |

## Places

| JP | EN / FR |
|---|---|
| ワイドヒル / アップリバー | Widehill / Upriver |
| ハイパラダイス | High Paradise |
| ウォール | Wall |
| グランドベース (ship) | the Grand Base |
| セントラルの遺跡 | the Central Ruins / les ruines de Central |
| ハンバー高原 | the Humber Plateau / le plateau de Humber |
| アローバレー | Arrow Valley |
| リバーポイント | River Point |
| オーエンポート | Owenport |
| ノルマンディ | Normandy / Normandie |
| チェッカーサークル | Checker Circle |
| マジスンスクエアガーデン | Madisun Square Garden |
| 天空のファクトリー | the Sky Factory / l'Usine Céleste |
| ベースボーラー神殿 | the Baseballer's Temple / le temple du Baseballeur |
| 光の池 | the Pool of Light / l'Étang de Lumière |
| 大門 | the Great Gate / la Grande Porte (Owenport) |
| ラーフジーデ | Rafziede |
| ドーム | Dome |
| マジスン | Madisun |
| ザワークラウト(球場) | Sauerkraut (Stadium) / le stade Sauerkraut |
| サイドビーチ | Side Beach |
| イタコ(の)村 | Itako Village / le village d'Itako |
| パシフィックの遺跡 | the Pacific Ruins / les ruines de Pacific |
| マンガの林 | the Manga Grove / le Bosquet aux mangas |
| 壁の穴 | the Hole in the Wall / le Trou-du-Mur |
| 海神の神殿 | the Temple of the Sea God / le temple du dieu de la Mer |
| 聖選手の門 | the Holy Players' Gate / la Porte des Joueurs Sacrés |
| 地堂重工 | Jido Heavy Industries / Industries lourdes Jido |
| 大山脈 | the Great Range / la Grande Chaîne |
| アイスプレーン / 氷原 | Ice Plain / the ice fields, la plaine glacée |
| グランドベース (FR) | le Grand Base (masculine) |

## Items named in dialogue

| JP | EN | FR |
|---|---|---|
| マンガ(のほん) | manga | manga |
| トウモロコシ | corn | maïs |
| 紅のバット | the Crimson Bat | la Batte Pourpre |
| 根性の舵 | the Helm of Guts | le Gouvernail du Cran |
| 努力の櫂 | the Oar of Effort | la Rame de l'Effort |
| 不屈のシルク | the Silk of Grit | la Soie de Ténacité |
| 暗黒の鍵 | the Dark Key | la Clé des Ténèbres |
| 遺跡の石版 | the Ruins Tablet | la tablette des ruines |
| 石版の解読メモ | the tablet notes | les notes de déchiffrage |
| つるはし | pickaxe | pioche |
| 削岩機 | rock drill | foreuse |
| 特効薬 | miracle cure | remède miracle |
| 山本の写真 | Yamamoto's photo | la photo de Yamamoto |
| 雨の紋章 | the Rain Crest | le Blason de la Pluie |
| パスワードのメモ | the password note | la note du mot de passe |
| チアガールセット | cheer outfit | tenue de pom-pom girl |
| 倉庫の鍵 | the warehouse key | la clé de l'entrepôt |
| クリスタルの鍵 | the Crystal Key | la Clé de cristal |
| コルトの名刺 | Colt's business card | la carte de visite de Colt |
| 許可証 | permit | laissez-passer |
| ベン山田の手紙 | Ben Yamada's letter | la lettre de Ben Yamada |
| オルゴール | music box | boîte à musique |
| ホーリーマグナム / エクスカリバー | Holy Magnum / Excalibur | Holy Magnum / Excalibur |
| 雨の群雲のバット | the Rain Cloud Bat | la Batte des Nuées de Pluie |
| 深緑のバット | the Deep Green Bat | la Batte Vert Profond |
| しこんのバット | the Violet Bat | la Batte Violette |
| 千年杉のバット | the Thousand-Year Cedar Bat | la Batte en cèdre millénaire |
| 岩石のバット | the Boulder Bat | la Batte de Roc |
| 炎のバット | the Flame Bat | la Batte de Feu |
| 究極のバット | the ultimate bat | la batte ultime |
| 先駆者の羽 | Pioneer's Feather | la Plume du Pionnier |
| 秘伝の書 / 聖球の書 | secret manual / Holy Ball Book | traité secret / Livre des Balles Sacrées |
| 通行許可証 | travel permit | laissez-passer |
| ペガサス・ドラゴン・サラマンダー・フェニックス・ケンタウロス・グリフォン・ユニコーン・ロック鳥・人魚 (紋章) | Pegasus, Dragon, Salamander, Phoenix, Centaur, Griffin, Unicorn, Roc, Mermaid crest | Pégase, Dragon, Salamandre, Phénix, Centaure, Griffon, Licorne, Roc, Sirène |
| 砕岩機 | rock drill (same as 削岩機) | foreuse |
