# Karm Kaand · Final game script

This file is the source of truth for the game’s story, chapter order, dialogue, narrative choices, and scene transitions. It supersedes the earlier story briefs and drafts on those points.

| Chapter | When | What the player does |
| --- | --- | --- |
| 1. Ek Sach Do | Friday | Walk through the marksheet dream, chat with Ira, and go to Chai Point. |
| 2. Kal Shaam Chhat Pe | Saturday and Sunday afternoon | Meet Ira on the roof and visit her house to exchange mock papers. |
| 3. Bag Ke Badle Naksha | Sunday evening and night | Take Shamsher’s deal, retrieve Bajrangi’s bag, and find Nakul. |
| 4. Aaj Raat | Sunday night | Plant the mic at Ira’s house, get out unseen, and collect the map. |
| 5. Wahi Sawaal | Monday night to results morning | Copy the question paper, sit the exam, and face Ira’s call. |

### Script and play conventions

- The player controls walks between locations and the climbing, carrying, and stealth sequences. Reaching the marked conversation spot triggers the authored cameras and character movements.
- Advance skips the current line and its remaining pause. Reply choices wait for input unless a timer is specified. The scene still applies the chosen outcome and displays the next objective when it ends. At a location handoff, the map marks the next destination. Extra guidance belongs in the optional hint.
- Numbered lines are voiceover. Bracketed expressions describe vocal delivery and belong in the ElevenLabs voice input. Keep line IDs, camera directions, UI text, and effects out of the voice input. Phone chats and notifications are text unless a line is explicitly voiced.
- The people, institutions, exam, and security are fictional. All characters are adults. Depict crimes through the game’s fictional interactions. Armed characters serve as a threat. Kabir stays unarmed, and nobody is shot.

## 1. Ek Sach Do

### Friday morning · The dream

*Start on black. A phone buzzes against wood. Cut from the ceiling fan to the phone beside Kabir.*

**Phone · Manu:** Oye Kabir, mock ka result aa gaya na? Kitne marks aaye?

**D010 · Kabir** — [sleepily] Good morning bhi bol sakta tha.

*Close on his thumb. He types “Theek the,” deletes it, then types “38.” The cursor starts blinking to the sound of his heartbeat. Cut to a corridor of hanging marksheets. Give the player control of Kabir’s walk. Each frame hangs a little lower than the last.*

| Frame | Voice |
| --- | --- |
| Class 10 · 91% | **D020 · Mummy** — [proudly] Mera beta engineer banega! |
| Class 12 · 74% | **D030 · Mausi** — [reassuring] Koi baat nahi. Kabhi kabhi ho jaata hai. |
| Mock 1 · 61/180 | **D040 · Papa** — [gently] Agli baar, beta. |
| Mock 2 · 52/180 | **D050 · Papa** — [subdued] Hmm. |
| Coaching poster · Nakul Sethi, AIR 9 | **D060 · Mummy** — [encouraging] Dekh, yeh bhi toh tumhari coaching se hai. |
| Mock 3 · 38/180 | *Silence. Papa’s chair and the scooter stand are empty.* |

*At the end of the corridor, the camera catches Kabir’s face in the mirror. Hold for a beat.*

**D070 · Kabir** — [quietly] Daant dete toh theek tha.

*The corridor holds still, Kabir in it and the 38 hanging beside him. Then the whole picture turns out to be a flat panel the size of the screen. A girl in a mustard dupatta walks in beside it, in front of it and bigger than anyone in it, plants both hands on its edge and leans in. Keep her face out of view.*

**D080 · Girl** — [out of breath] Zara side. Bhaari hai.

*She shoves the picture sideways in heavy, uneven heaves. It scrapes and tips on its corner; its edge shows, and behind it there is only black. Inside the picture the jolt knocks the 38 off its cords and it breaks. She pushes the picture right off the screen, and the black becomes the Hinge chat.*

### Hinge · On-screen chat

*The player taps to send Kabir’s replies. Manu’s message remains unanswered.*

**Kabir:** Chai pe chalein? Marks ki baat nahi karenge.  
**Ira:** Done. Paanch baje, photocopy shop ke paas Chai Point.  
**Kabir:** Pehchaan logi?  
**Ira:** Jo sabse zyada nervous dikhega, usse poochh lungi.

*Close the chat and return to the third-person camera outside Kabir’s PG. The player walks through the coaching street to Chai Point.*

**Objective:** Shaam 5 baje Chai Point par Ira se milo.

### Friday, 5 p.m. · Chai Point

*When Kabir reaches the table, show the Shak tutorial. The first question is practice. Two wrong replies across the next two questions end the date. When the player selects **Continue**, cut to a wide shot from across the street. Kabir sits and sets his phone down. A mustard dupatta enters the frame. Ira’s chair scrapes on the pavement, briefly echoing the dream. Reveal her face as he looks up.*

**C010 · Ira** — [curious] Kabir?  
**C020 · Kabir** — [slightly nervous] Haan. Itni jaldi pehchaana?  
**C030 · Ira** — [with a smile] Maine bola tha na, jo sabse zyada nervous dikhega usse poochhungi. Tumne mujhe dekhte hi phone ulta kar diya.  
**C040 · Kabir** — [a little too quickly] Screen pe dhoop pad rahi thi.  
**C040a · Ira** — [low, amused] Achha? Dhoop ne kaan bhi laal kar diye?  
**C040b · Kabir** — [caught, half a laugh] Itna pata chal raha hai?  
**C050 · Ira** — [warm, a pause before the question] Thoda sa. Chalo, ek kaam karte hain. Ek sach tum bolo, ek main?

**On-screen goal:** Date enjoy karo.

**First reply · The score**

| Kabir | Ira |
| --- | --- |
| **C061** — [hesitant] Tumne poochha nahi, par bata deta hoon… mere thirty-eight aaye. | **C062** — [warm, then matter-of-fact] Achha laga ki tumne khud bataya. Ab meri baari. Mere Papa Sanjeevani exam office mein kaam karte hain. |
| **C063** — [trying to sound casual] Sach? Main bilkul nervous nahi hoon. | **C064** — [low, dry] Haan, phone ulta karna toh tumhara style hai. |
| **C065** — [feigning confidence] Main topper hoon. | **C066** — [deadpan] Achha. Kis cheez mein? |

*The honest reply plays C061, C061a, C061b, C062, C067, C068.*

**C061a · Ira** — [surprised and teasing] “Marks ki baat nahi karenge.” Yeh toh tumne bola tha.  
**C061b · Kabir** — [plainly] Haan. Tum poochhti, toh shayad jhooth bol deta.  
**C067 · Kabir** — [perks up] Exam office? Matlab, jahan paper…  
**C068 · Ira** — [smiles, watching how he answers] Haan. Office ka naam lete hi sabko papers yaad aa jaate hain. Waise, tumhare Papa kya karte hain?

*Only the honest reply advances the first question, and the meter appears with the choices. On C062, Kabir’s hand stops turning the cup and the stall noise recedes for a beat. The goal changes to “Baatein nikalwao” on C067.*

**Second reply · Rao’s work**

| Kabir | Ira |
| --- | --- |
| **C071** — [too eager] Uncle ghar pe bhi exam ke papers laate hain? | **C072** — [smile fades] Maine tumhare Papa ke baare mein poochha tha. |
| **C073** — [conversational] Mere Papa toh dukaan ka hisaab bhi khaane ki mez pe karte hain. | **C074** — [casually] Mere Papa ki alag study hai. Usme unko ek file bhi idhar se udhar nahi chahiye. |
| **C075** — [trying to be funny] Toh tumhe paper pehle mil jaata hoga? | **C076** — [weary] Yeh joke school se sun rahi hoon. Agla. |

*After C074:*

**C077 · Kabir** — [smiling] Aur tum? Tumhari mez pe bhi sab apni jagah pe hota hai?  
**C078 · Ira** — [smiles into her glass] Meri mez pe toh pehle jagah dhoondhni padti hai.

*C073 advances. The other replies raise suspicion and return to the choice if there’s room left on the meter.*

*Kabir’s phone lights up with “Mummy calling.” The player can answer or let it ring. If Kabir answers, keep the camera on him. If he lets it ring, Mummy sends the scooter and fees news by text. Hold on Kabir as he reads it.*

**C080 · Mummy** — [gently, matter-of-fact] Papa ka scooter bik gaya. Fees bhar denge. Tu fikr mat kar.  
**C081 · Kabir** — [quietly] Achha… Papa wahin hain?  
**C082 · Mummy** — [gently] Haan. Doon phone?  
**C083 · Kabir** — [a slight hesitation] Nahi. Main ghar jaake karta hoon.

*Answered or missed, the call leads here:*

**C084 · Ira** — [warm, gives him room] Sab theek?  
**C085 · Kabir** — [trying to keep it small] Papa ne scooter bech diya. Meri fees ke liye.  
**C086 · Ira** — [a beat, gently brings back the game] Ek aur sach. Do tumhare, ek mera. Kya poochhoge?

**Third reply · Seeing her again**

| Kabir | Ira |
| --- | --- |
| **C091** — [too casual] Agli baar tumhare ghar chalein? | **C092** — [guarded] Abhi toh yahaan ki chai bhi baaki hai. |
| **C093** — [sincerely] Agli baar mock saath mein dekhte hain? Pehle meri galtiyaan. | **C094** — [warms up, smiles at the end] Haan, mera bhi dekhna. Ek sawaal mein gyaarah minute laga diye maine. Lo, ab barabar. |
| **C095** — [overconfident] Main tumhe padha doon? | **C096** — [cool, a little dry] Tuition chahiye hogi toh bol doongi, sir. |

*C093 advances. The other replies raise suspicion. If Shak fills at any point, Ira sets her cup down and leaves. Show **KAAND HO GAYA** and retry the date.*

**C097 · Ira · Failed date** — [quiet, disappointed] Tum date pe aaye the ya interview lene?

**The simultaneous notification**

*Both phones buzz at once. Cut to both screens in one shot.*

**WhatsApp · Margin | All Batches:** Kal mock discussion apne batch mein hoga. Original paper le aana.

**C100 · Ira** — [genuinely surprised] Tum bhi Margin mein ho?  
**C110 · Kabir** — [surprised, then relaxed] Haan. Shaam wala batch. Tum?  
**C120 · Ira** — [casually] Dopahar. Tum log aate ho tab tak main nikal chuki hoti hoon.  
**C120a · Kabir** — [working it out] Toh ab tak bas timing kharaab thi?  
**C120b · Ira** — [slow, with a smile] Lagta toh hai. Ab kya karoge?  
**C130 · Kabir** — [lightly teasing] Toh tumhara gyaarah minute wala sawaal kab dekhun?  
**C140 · Ira** — [warmly] Kal shaam chhat pe aa jao. Mera paper main laaungi. Tum apna le aana.  
**C150 · Kabir** — [a little self-conscious] Marks dikh rahe honge.  
**C160 · Ira** — [fondly amused] Kabir, tum bata chuke ho.

*Ira picks up her phone and leaves. Hold on Kabir’s smile, then return control.*

**Objective:** Kal shaam Margin ki chhat par Ira se milo. Apna mock paper le jaana.

## 2. Kal Shaam Chhat Pe

### Saturday sunset · Coaching rooftops

*The player walks Kabir up to the roof and approaches Ira by the parapet. On arrival, cut to a two-shot. Ira has her mock paper folded to the question she got stuck on.*

**RF010 · Ira** — [lightly teasing] Paper laaye?  
**RF020 · Kabir** — [dryly] Haan. Tum seedha gyaarah minute wale pe pahunch gayi?  
**RF030 · Ira** — [casually] Haan, par pehle udhar chalo. Tanki wali chhat se sunset poora dikhta hai.

*Ira leads him to the adjoining roof. Give the player control to follow her and climb onto the raised slab beside the water tank. The **Haath do** prompt hands off to Kabir reaching down for Ira. He helps her up and they sit side by side. Resume the cinematic.*

**RF040 · Ira** — [quietly pleased] Haan. Yahaan se dekho.  
**RF050 · Kabir** — [softly] Achha hai. Paper kholne ka mann nahi kar raha ab.  
**RF060 · Ira** — [warmly] Toh kal ghar aa jao. Dopahar ko. Dono papers dekh lenge.  
**RF070 · Kabir** — [casually] Uncle bhi honge?  
**RF080 · Ira** — [matter-of-fact] Haan. Subah Shamsher se milne jaayenge, phir ghar pe hi hain.  
**RF090 · Kabir** — [curious] Shamsher?  
**RF100 · Ira** — [offhand] Papa ke office ka guard. Junkyard mein ek kamra hai, wahin rehte hain. Papa bolte hain, unse koi favour mat lena. Baad mein yaad dilaate hain.  
**RF110 · Kabir** — [a brief pause, then warmly] Achha. Kal dopahar, pakka.  
**RF120 · Ira** — [lightly teasing] Red pen le aana. Mera wala khatam hai.

*Stay wide for a beat. Ira looks back at the sunset. Kabir does too, a beat later.*

### Sunday afternoon · Ira’s house

*Cut to Kabir’s room. His mock and a red pen are on the desk. He picks them up. Return control so the player can walk to Ira’s house. An iron gate stands shut in front of her door. The player opens it (**Gate kholo**) and walks in.*

**Objective:** Ira ke ghar jao. Mock paper aur red pen le jaana.

*The cinematic begins at the front door. Cut from Ira opening it to both of them at the dining table with their papers spread out. Frame the open study door behind them as Rao passes. The daytime visit lasts about twenty seconds.*

**IH010 · Ira** — [warmly] Papa, yeh Kabir hai. Hum mock dekh rahe hain.  
**IH020 · Rao** — [friendly] Achha hai. Jahaan atko, mujhe bula lena.

*Black. **A few hours later.** A splash opens on Ira circling a line on Kabir’s paper. He reaches for it as he gets up to leave. She keeps a finger on the page.*

**IH030 · Ira** — [lightly teasing] Ruko. Abhi aadha hi check hua hai. Paper chhod jao.  
**IH040 · Kabir** — [amused] Pen bhi?  
**IH050 · Ira** — [dryly] Woh toh isi kaam ke liye mangwaaya tha.

*Ira walks him to the door. A man in dark glasses crosses the lane and unlocks a small room just inside the junkyard gate.*

**IH060 · Ira** — [offhand] Woh dekho. Shamsher. Kal bataaya tha na?  
**IH065 · Ira** — [lowering her voice] Papa se suna hai, yeh kaafi galat kaam bhi karta hai. Poochhti hoon, toh batate nahi.

*Close on Kabir, still looking at the junkyard. We hear him think.*

**IH070 · Kabir** — [to himself, interested] Galat kaam?

*Ira goes inside. Kabir takes a step toward home, then looks back at the junkyard. Return control. The player walks across to Shamsher.*

**Objective:** Gali ke saamne junkyard mein Shamsher se milo.

## 3. Bag Ke Badle Naksha

### Sunday evening · Shamsher’s offer

*When Kabir reaches the room, Shamsher tips his head and leads him further into the yard. The player follows. When they stop, start wide with the street just falling out of frame. Let the conversation run about a minute.*

**JY010 · Shamsher** — [casually, trailing off] Kuch loge? Chai, ya…

*Kabir waits for him to finish. Shamsher doesn’t.*

**JY020 · Kabir** — [uncertain] Ya?  
**JY030 · Shamsher** — [dryly] Chai nahi peete? … Exam ka kuch kaam hai?  
**JY035 · Kabir** — [caught off guard] Sir, aapko kaise pata main aise kisi kaam ke liye aaya hoon?  
**JY036 · Shamsher** — [matter-of-fact] Shakal dekhi hai apni? Aankhon ke neeche gaddhe. Aur yeh bag… zip kab se tooti hai?

*Kabir looks down. He’s been holding his own bag shut with one hand.*

**JY037 · Shamsher** — [quietly] Bahut saal ho gaye is sheher mein. Har saal chehre naye hote hain. Exam se pehle wali shakal wahi rehti hai.

*Hold on Kabir. For a second he looks relieved that he doesn’t have to explain himself.*

**JY040 · Kabir** — [low, careful] Sir… exam mein kuch madad ho sakti hai kya?  
**JY070 · Shamsher** — [evenly, listing it] Naksha, printing machine, paper kahan rakha hota hai… sab bata dunga. Bas ek kaam kar de.  
**JY080 · Kabir** — [too quickly] Kya?  
**JY090 · Shamsher** — [evenly] Adhoori building mein Bajrangi ka bag pada hai. Woh le aa.  
**JY100 · Kabir** — [wary] Bag mein kya hai?  
**JY110 · Shamsher** — [deadpan] Imaandaari. Kilo ke hisaab se deta hoon.

*Kabir gives a small laugh. Shamsher waits for it to die.*

**JY115 · Shamsher** — [quiet, businesslike] Laayega?

*Kabir nods. Shamsher walks back toward his room. Return control.*

**Objective:** Adhoori building se Bajrangi ka bag lao aur Shamsher ko do.  
**Map:** Mark the unfinished building and Shamsher’s room as the return point.

### Sunday night · The unfinished building

*The player travels to the unfinished building, climbs through the site, and gets past Bajrangi’s goons. Moving lights show the cameras’ coverage. Pale shaded patches turn with the goons and show where they can see. Getting spotted brings up **KAAND HO GAYA** and returns the player to the last checkpoint.*

*Kabir loads Bajrangi’s sports bag onto the cart and takes it out of the building. The bag stays zipped through the return trip. Keep the camera on Kabir and give the player control back to the junkyard.*

**Objective:** Bag le kar junkyard mein Shamsher ke paas wapas jao.

### The handoff · What’s in the bag

*The cinematic begins when Kabir arrives with the bag. Shamsher looks down at it, then nods toward the room behind him.*

**JY210 · Kabir** — [tired, expectant] Le aaya, sir. Naksha?  
**JY220 · Shamsher** — [casually] Pehle bag andar rakh. Phir mere paas aa.

*Return control so the player can push the bag inside. Shamsher stays outside and photographs the handoff from the doorway. Once the player reaches the marked spot and Kabir lets go of the handle, the bag moves. Cut the music.*

**BG010 · Voice inside the bag** — [muffled, hesitant] Koi hai?

*Show **Hold to open the zip**. Kabir opens it just enough to see a face. Briefly flash the topper poster from the dream. Nakul is nineteen, awake and unhurt.*

**BG020 · Kabir** — [under his breath] Nakul Sethi?  
**BG030 · Nakul** — [low, urgent] Shamsher bahar hai?  
**BG040 · Kabir** — [quietly] Haan.  
**BG050 · Nakul** — [trying not to panic] Zip khuli rehne de. Please.

| Five-second choice | Staging and result |
| --- | --- |
| **Zip khuli chhodo** | Kabir takes his hand off the open zip. Nakul sends the post-credits message. |
| **Zip band karo** or time runs out | Hold on Kabir as the zip closes. Shamsher sends the post-credits message. |

*The bag stays inside. Return control for the walk back to Shamsher.*

### Shamsher changes the deal

*When Kabir reaches him, Shamsher is looking at his phone. Keep the room door in the background.*

**JY230 · Shamsher** — [without looking up] Kuch dekha?  
**JY240 · Kabir** — [after a beat] Nahi. Naksha de dijiye.  
**JY250 · Shamsher** — [evenly] Ek kaam aur hai.

*Shamsher puts a small mic on the table. Kabir leaves it there.*

**JY260 · Kabir** — [holding back anger] Aapne bola tha bag ke badle naksha.  
**JY270 · Shamsher** — [calmly] Rao sahab ko mujh pe shak hai. Mujhe sunna hai woh kya jaante hain. Aaj raat yeh unki study mein rakh de.  
**JY280 · Kabir** — [firm, but quiet] Main Ira ke ghar wapas nahi jaa raha.

*Shamsher turns his phone around. It shows Kabir pushing the bag through the doorway.*

**JY290 · Shamsher** — [almost gentle] Ira ko bhej doon? Woh poochhegi bag mein kya tha. Usko bhi “nahi dekha” bolega?

*Hold on Kabir. He can see the lane toward Ira’s house. He looks at the mic before picking it up.*

**JY300 · Shamsher** — [businesslike] Kaam ho jaaye toh aa jaana. Naksha mil jaayega.

**Objective:** Aaj raat Ira ke ghar wapas jao. Rao ki study mein mic rakho.

## 4. Aaj Raat

### Sunday night · Plant the mic

**Objective:** Ira ke ghar ki deewar chadho, Rao ki study mein mic rakho, aur bina pakde niklo.

1. **Climb.** Give the player control at the foot of the wall outside Ira’s house. From there, the player can watch the moving camera lights sweep the courtyard, wall, and study window. The lit area represents detection. The player can pause at a secure hold. The sweep and climb cues stay consistent on retries.
2. **Enter.** At the study window, the player times **Roll inside** and lands crouched. Crossing a moving light means Kabir is caught. Inside, a ceiling fan and a chair scraping elsewhere in the house establish that people are home. The study looks as it did that afternoon.
3. **Plant.** Show **Mic rakho** at the bookshelf. The mic wobbles. Kabir’s mock paper lies on the desk, partly marked in Ira’s red pen. In the margin is Rao’s note, “Ladka mehnati hai. Madad karna.” Hold on the note as Kabir tears off a corner to steady the mic.

**MH010 · Kabir** — [barely audible] Sorry, sir.

**Objective update:** Mic lag gaya. Khidki se bahar niklo aur deewar se neeche utro.

4. **Leave.** Restore control inside the study. The player gets back out through the window, descends, and reaches the lane. The mission clears only when Kabir is back on the ground and out of sight.

*On detection, the light stops on Kabir. On a slip during the climb or descent, there’s a sharp scrape and a light comes on inside. Either failure shows **KAAND HO GAYA** and restarts at the foot of the wall.*

**Optional hint:** Light ka sweep dekho. Roshni hatne par chadho.  
**After escape:** Shamsher ke paas wapas jao. Naksha lo.

### Sunday night · The map

*Start when Kabir reaches Shamsher’s doorway. Shamsher has two cups of chai. He slides one toward Kabir, who stays standing.*

**MP010 · Kabir** — [low, still catching his breath] Mic laga diya. Ab naksha.  
**MP020 · Shamsher** — [calmly] Study mein?  
**MP030 · Kabir** — [short] Haan. Study mein.

*Shamsher takes a folded sheet from under his cup and opens it between them. Cut to the two rooms marked by hand.*

**MP040 · Shamsher** — [matter-of-fact] Yeh controller ka cabin. Paper wahin hai. Yeh records room. Yahaan photocopier hai.  
**MP050 · Kabir** — [checking] Kal raat tak wahin rahega?  
**MP060 · Shamsher** — [evenly] Kal raat hi jaana. Parson subah tera exam hai.

*Kabir takes the map. He looks at the phone lying face down on the table.*

**MP070 · Kabir** — [quietly] Aur photo?  
**MP080 · Shamsher** — [mildly] Ira ko nahi bheji.

*Kabir waits. Shamsher picks up his chai. Cut to Kabir folding the map along its old crease.*

**Objective:** Kal raat Sanjeevani exam office jao. Question paper ki copy lo aur original wahin rakho.  
**Map:** Controller ka cabin aur photocopier wala records room marked hain.

## 5. Wahi Sawaal

*The chapter has two parts. **Final One** starts when Kabir has planted the mic and Shamsher has given him the map. **Anjaam** starts when he leaves the exam office with the copy, and plays the last sequence. Each opens with its name on black, then the picture splashes in.*

### Final One · Monday night into Tuesday · Sanjeevani exam office

*Fade to Monday night in Kabir’s room. The map is on his desk. Return control. The player travels to the exam office and completes the four steps. Each guard’s vision is a pale lit patch that turns with the guard’s gaze, using the same rule as the goons at the unfinished building. If Kabir enters a lit patch and is caught, show **KAAND HO GAYA** and restart from the last checkpoint.*

1. **Controller ke cabin se question paper lo.**
2. **Records room mein paper ki copy nikalo.**
3. **Original paper cabin mein wapas rakho.**
4. **Copy le kar office se bahar niklo.**

*Just after Kabir puts the original back, Rao walks in to check the paper. Kabir ducks out of sight. Show a white sleeve, a pen on the register, and **M. Rao · 1:10 a.m.** This is the only signature. Give control back when Rao leaves. The mission clears when Kabir reaches the street with the copy.*

### Anjaam · Tuesday to Wednesday · The fall

*Run the montage in roughly thirty seconds, with a hold for the final choice. The question paper is real. Rao had nothing to do with the leak. The extra photocopy exposes it, and his signature makes him the suspect.*

| Time | Picture and sound |
| --- | --- |
| 0–6 sec | Kabir emerges into the empty street. Hard cut to his room. The copy lands under the desk lamp. A formula, a crossed-out answer, and a window turning blue show him studying through the night. |
| 6–10 sec | **Tuesday morning.** Match cut from the question he studied to the exact same question in the exam booklet. His pen moves before he finishes reading. |
| 10–14 sec | **Wednesday morning.** Kabir’s result loads on his phone. **AIR 1.** A news notification covers the result. |
| 14–20 sec | A TV flashes **SANJEEVANI PAPER LEAK**. Cut to Rao being taken away. Play **END005** over the arrest. |
| 20–25 sec | At Ira’s door, the mic is taped beside Kabir’s graded mock. The missing corner has been fitted back into place. In red pen, **“Tumhe aata tha.”** Kabir’s phone lights up with **Incoming call · Ghar**. |
| 25–30 sec | Kabir answers expecting his father. Ira speaks from Kabir’s home. His father is audible farther away. |

**END005 · News anchor** — [brisk, on TV] Photocopier mein ek copy zyada. Register mein sirf ek naam. M. Rao.  
**END010 · Ira** — [quiet, steady] Main tumhare ghar pe hoon. Shuru tum karoge, ya main karun?  
**END020 · Papa** — [from farther away, concerned] Kabir? Kya baat hai, beta?

*Hold for the final reply choice. The options are on-screen only. Kabir takes a breath. Cut to black before he speaks, regardless of which option the player picks.*

- **Papa, maine…**
- **Papa, yeh jhooth bol rahi hai.**

*Hold in silence, then bring up **TO BE CONTINUED**.*

### After the credits

*One buzz in the dark. Show the message chosen by the zip state in the junkyard.*

| Bag choice | On-screen message |
| --- | --- |
| Zip left open | **Nakul:** Zip khuli chhodi thi tune. Isliye pehle tujhe bata raha hoon. Main bahar hoon. |
| Zip closed or timer expired | **Shamsher:** Bag khaali hai. Woh bhaag gaya. Aur usne tera chehra dekha hai. |
