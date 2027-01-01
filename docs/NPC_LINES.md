# NPC lines

Proposal, 1 January 2027. Every exchange here is for people Kabir can walk up to, doors he can knock on, and guards he sneaks past. [SCRIPT.md](story/SCRIPT.md) stays the source of truth: none of its lines are changed or repeated here. None of these lines has a recorded voice; they are captions until someone records them.

## How to read this file

- Each block is one person. The heading gives the code key: `street:0` is the first entry of `casts.street` in `src/cast.js`, the same ID that `life.talk` already saves.
- `@1` to `@5…` is the story stage. A blank line separates two exchanges, and each is a variant. Play them in order, then start again.
- **Every line names its speaker, and the first line is whoever speaks first.** Vendors, guards, gossips and residents usually open. Kabir opens when he has a question.
- `@repeat` plays from the third press within a minute, in place of the normal exchange.

| Stage | When in the story | Condition (connected city) | What Kabir knows |
| --- | --- | --- | --- |
| `@1` Swipe & Score | Friday, before the date | `chapter === 1` | 38/180. Meeting a girl from Hinge at five. |
| `@2` Dad's Home? | Saturday and Sunday | `chapter === 2` | Ira's father works at the exam office. |
| `@2 sat` | Saturday only | `chapter === 2` and `ira === 'rooftop'` | Going up to the roof with his paper. |
| `@2 sun` | Sunday only | `chapter === 2` and `ira === 'house'` | Going to Ira's house with a paper and a red pen. |
| `@3` Just a Bag | Sunday evening into night | `chapter === 3` | Has met, or is about to meet, Shamsher. |
| `@4` Night at Ira's | Sunday, late night | `chapter === 4` | Has to plant the mic, or has just done it. |
| `@5 night` | Monday night | `chapter === 5`, `!studied`, `!examOver` | Has the map, maybe the copy. Exam in the morning. |
| `@5 exam` | Tuesday morning | `studied && !examOver` | Knows the paper already. |
| `@5 results` Earned It! | Wednesday onwards | `examOver` and `endBeat` is `call` or `complete` | AIR 1. The leak is on TV. Rao has been taken away. |

`@2 sat` and `@2 sun` variants join the plain `@2` ones on that day.

`@5 exam` is only reachable in the old separate-places mode (`?world=0`), because the connected city plays Tuesday and Wednesday as the closing montage.

**Secrets.** Nobody before `@5 results` mentions a leak, an arrest or an AIR 1. Nobody at any stage says what was in the bag, links Rao to Ira, or suspects Kabir aloud. Suspicion is always accidental.

---

## Coaching Street

### street:0 · Gopi chacha, spice seller

Existing key `spice seller`. Prompt: "Talk to the spice seller". Behind the masala counter, rates on a card. Thinks every problem is a seasoning problem.

```text
@1
Gopi: Haldi, mirch, jeera! Beta, kya doon?
Kabir: Chacha, PG mein chulha hi nahi hai.
Gopi: Toh haldi doodh mein daal. Mock ki chot pe bhi lagti hai.

Kabir: Lal mirch kaise di, chacha?
Gopi: Paintaalis ki sau gram. Aankh mein mat lagana.
Kabir: Aankhon ke liye toh aaj ka result hi kaafi hai.

Gopi: Tu Margin mein padhta hai na? Wahan masala kitna daalte hain?
Kabir: Fees mein poora. Notes mein thoda.

@2
Gopi: Aaj baal bana ke? Kahan chala?
Kabir: Bas, kisi ko apna mock paper dikhana hai.
Gopi: Paper dikhane koi baal bana ke nahi jaata, beta.

@2 sun
Kabir: Chacha, red pen hoga aapke paas?
Gopi: Lal mirch hai. Galti pe chhidak de, dobara nahi karega.

@3
Gopi: Dukaan samet raha hoon. Kuch lena hai toh bol.
Kabir: Nahi chacha, bas nikal raha tha.
Gopi: Tere bag ki zip khuli hai. Jeera hota toh poori gali mein bikhar jaata.

Kabir: Chacha, koi cheez bina sawaal ke mil jaaye toh?
Gopi: Toh le lena. Bas daam baad mein pata chalega.

@4
Gopi: Itni raat ko? Masala nahi, neend kharid, beta.
Kabir: Neend kahan milti hai?
Gopi: Peeche poster laga hai. Gumshuda. Pichhli baar pariksha se pehle dekhi gayi.

Kabir: Aap abhi tak yahin?
Gopi: Masala raat ko hi peesta hoon. Din mein toh coaching peesti hai, shor ho jaata hai.

@5 night
Gopi: Kal exam hai na? Yeh le, saunf. Muft.
Kabir: Saunf se marks aate hain?
Gopi: Nahi. Par muh ka swaad theek rehta hai, jo bhi aaye.

@5 exam
Gopi: Ja beta. Aaj poora bazaar tere saath hai.
Kabir: Bazaar ko syllabus pata hai?
Gopi: Nahi. Isiliye toh hum raat ko sote hain.

@5 results
Gopi: Arre, AIR 1! Tu toh wahi hai jisne aaj tak haldi nahi kharidi.
Kabir: Chacha, thoda dheere.
Gopi: Kyun? Topper bhi ab chhup ke chalenge?

Kabir: TV pe kya chal raha hai, chacha?
Gopi: Paper leak. Main mirch mein eent milaun toh jurmana. Woh karein toh breaking news.

@repeat
Gopi: Phir aa gaya? Ab toh jeera bhi tujhe pehchaanta hai.
```

### street:1 · Ramdeen, pot seller

Existing key `pot seller`. Prompt: "Talk to the pot seller". Matke, gamle and bamboo baskets. Slow, patient, tests everything with a knuckle.

```text
@1
Ramdeen: Aao beta. Matka utha ke dekho, thok ke bhi dekho.
Kabir: Thokne se kya pata chalta hai?
Ramdeen: Kaccha hai ya pakka. Tum logon ka mock bhi yahi hai na?

Kabir: Yeh matka kitne ka hai?
Ramdeen: Dedh sau. Dhakkan saath mein.
Kabir: Coaching mein dhakkan alag se milta hai.

Ramdeen: Beta, dhyaan se. Gamle neeche rakhe hain.
Kabir: Sorry, neeche dekh nahi raha tha.
Ramdeen: Koi baat nahi. Is gali mein sab upar poster dekhte hain aur neeche main nuksaan ginta hoon.

@2
Kabir: Kaka, gamla kitne ka hai?
Ramdeen: Sattar. Paudha apna laana.
Kabir: Phir rehne do. Mujhse notes nahi sambhalte, paudha kya sambhlega.

@2 sun
Ramdeen: Kisi ke ghar jaa rahe ho? Khaali haath mat jaana.
Kabir: Matka le jaun?
Ramdeen: Pehli baar mein nahi. Pehli baar mein gamla theek rehta hai.

@3
Ramdeen: Haath dena beta, yeh bada wala andar rakhna hai.
Kabir: Bahut bhaari hai. Andar kya hai?
Ramdeen: Kuch nahi. Khaali cheez bhi bhaari hoti hai, umar ke saath pata chalta hai.

Kabir: Kaka, raat ko saamaan chori nahi hota?
Ramdeen: Matka chura ke bhaagega kaun? Bhaagega toh tootega.

@4
Ramdeen: Dheere chal beta. Raat ko matka girta hai toh poori gali jaagti hai.
Kabir: Main… dheere hi chal raha hoon.
Ramdeen: Haan, bilkul billi jaisa. Aadat hai kya?

@5 night
Kabir: Kaka, aap sone nahi gaye?
Ramdeen: Main yahin sota hoon. Matkon ki chowkidari hai. Aur tu?
Kabir: Main… revision ki.

Ramdeen: Ghabra mat. Mitti ko bhi ek raat bhatti mein bitaani padti hai.
Kabir: Aur jo bhatti mein toot jaaye?
Ramdeen: Uska gamla ban jaata hai.

@5 exam
Ramdeen: Paani pee ke ja, beta. Matke ka hai.
Kabir: Shukriya, kaka. Thanda hai.
Ramdeen: Thanda isliye hai ki matka apna kaam chup-chaap karta hai.

@5 results
Ramdeen: Poster pe tu hai kya? Yeh number ek wala?
Kabir: Haan, kaka.
Ramdeen: Achha. Thok ke dekha kisi ne?

Kabir: Kaka, woh gamla abhi bhi sattar ka hai?
Ramdeen: Tere liye muft. Topper ne hamara gamla dekha hai, likhwa dunga.
Kabir: Nahi, kaka. Mat likhwana.

@repeat
Ramdeen: Teen baar thok chuka hai, beta. Matka pakka hai. Ab le le ya jaane de.
```

### street:2 · Birju, chai seller

Existing key `street:shopkeeper`, which the wiring note says to retire. Prompt: "Talk to the chai seller". His own stall across the road; the date table is at Chai Point, his rival. Extends credit and opinions.

```text
@1
Birju: Adrak wali bana doon?
Kabir: Abhi nahi, bhaiya. Chai peene hi jaa raha hoon.
Birju: Kahin aur? Waah. Mere muh pe bol diya.

Kabir: Ek cutting, bhaiya. Khaate mein.
Birju: Tera khaata aur tera syllabus, dono kabhi poore nahi hote.
Kabir: Ek toh main poora kar dunga.
Birju: Kaunsa, yeh bhi bata de.

Birju: Aaj sab chup-chaap chai pee rahe hain. Result aaya kya?
Kabir: Mock ka.
Birju: Samajh gaya. Cheeni zyada daal deta hoon.

@2
Birju: Us din Chai Point pe do cup the tere saamne. Maine yahan se gine.
Kabir: Doosra cup ek dost ka tha.
Birju: Dost ka cup koi itni der tak nahi dekhta.

@2 sun
Kabir: Bhaiya, kisi ke ghar jaao toh kya bolte hain?
Birju: Namaste. Phir joote utaar ke chup.
Kabir: Aur uske Papa ghar pe hon toh?
Birju: Toh chup pehle, joote baad mein.

@3
Birju: Aaj chai bhi nahi, baat bhi nahi. Tabiyat theek hai?
Kabir: Haan. Thoda kaam hai.
Birju: Sunday ki shaam ko kaam ya toh mera hota hai ya chor ka.

Kabir: Bhaiya, strong wali dena. Lambi raat hai.
Birju: Padhai?
Kabir: …Practical.

@4
Birju: Arre, raat ko kahan? Band kar raha hoon.
Kabir: Ek dost ke ghar se kuch lena hai.
Birju: Itni raat ko kuch lene nahi jaate. Ya dene jaate hain, ya pakde jaate hain.

@5 night
Birju: Kal exam? Yeh le, double adrak. Paise result ke baad.
Kabir: Aur result kharab aaya toh?
Birju: Toh bhi paise result ke baad. Chai fail nahi hoti.

Kabir: Bhaiya, aaj bheed kam hai.
Birju: Sab kamre mein ratta maar rahe hain. Jo bahar hai, ya ho gaya hai ya ho nahi paayega.
Kabir: Main teesra wala hoon.

@5 exam
Birju: Pen hai? Admit card hai?
Kabir: Dono hain.
Birju: Toh chehra aisa kyun hai, jaise paper tune pehle hi dekh liya ho?

@5 results
Birju: AIR 1 meri chai pe bana hai! Board lagwa doon?
Kabir: Bhaiya, please mat lagwana.
Birju: Lag gaya. “Topper yahin udhaar leta tha.”

Birju: TV dekha? Kisi Rao sahab ko le gaye. Ek photocopy zyada nikli.
Kabir: …Haan. Dekha.
Birju: Aadmi shakal se seedha lagta hai. Photocopy toh ulti bhi nikal aati hai.

Kabir: Bhaiya, mera khaata kitna hua?
Birju: Chhod na. AIR 1 se paise lunga?
Kabir: Lo. Please. Kisi ek ka toh chuka doon.

@repeat
Birju: Chai peeni hai toh bol. Shakal dekhne ke paise nahi lagte, par line lagi hai.
```

### street:3 · Tiwari, Margin's gate guard

Replaces the generic `guard` lines at the coaching gate. Prompt: "Talk to the gate guard". He stops people, so he almost always speaks first.

```text
@1
Tiwari: Ruko. ID card?
Kabir: Bhaiya, main roz aata hoon.
Tiwari: Roz chehra badal jaata hai. Mock ke baad toh koi pehchaan hi nahi aata.

Tiwari: Gate ke saamne mat khade ho, beta.
Kabir: Kyun, kya hoga?
Tiwari: Photo mein aa jaoge. Phir log poochhenge, rank kitni hai.

Kabir: Bhaiya, mock ka result kahan laga hai?
Tiwari: Jahan sab chup khade hain, wahin.

@2 sat
Kabir: Bhaiya, chhat ka darwaaza khula hai?
Tiwari: Chhat pe aana mana hai. Pakde gaye toh ghar phone jaayega.
Kabir: Ghar toh result pe bhi phone jaata hai.
Tiwari: Haan, par us phone se meri naukri nahi jaati.

Tiwari: Mock discussion hai aaj. Original paper laaye?
Kabir: Laaya hoon.
Tiwari: Ulta pakda hai. Chalo, sab aise hi pakadte hain.

@2 sun
Tiwari: Aaj Sunday hai. Coaching band.
Kabir: Pata hai. Bas guzar raha hoon.
Tiwari: Chhutti ke din coaching ke aage se guzarna bimari hai, beta.

@3
Kabir: Bhaiya, guard log aate-jaate aadmi mein kya dekhte hain?
Tiwari: Haath. Khaali haath wala jaldi mein nahi hota.
Kabir: Mere toh khaali hain.
Tiwari: Haan. Phir jaldi kis baat ki hai?

Tiwari: Beta, bag khula hai tera.
Kabir: Zip tooti hui hai.
Tiwari: Banwa le. Khule bag pe guard ki nazar sabse pehle jaati hai.

@4
Tiwari: Kaun? Achha, tu. Itni raat ko gate pe?
Kabir: Neend nahi aa rahi thi.
Tiwari: In poster walon ko dekh le. Saal bhar se ek second nahi soye, phir bhi muskura rahe hain.

@5 night
Tiwari: Kal exam hai aur tu sadak pe?
Kabir: Hawa kha raha hoon.
Tiwari: Kha le. Kal hall mein pankha teri seat pe nahi hoga. Har saal yahi hota hai.

Kabir: Bhaiya, raat ki duty mein kabhi aankh lagti hai?
Tiwari: Guard ki aankh nahi lagti, beta. Bas band hoti hai.

@5 exam
Tiwari: Pen, admit card, paani?
Kabir: Teeno.
Tiwari: Ja phir. Nikal gaya toh poster, nahi nikla toh naya batch Monday se.

@5 results
Tiwari: Ruko, ID… arre, AIR 1 sir! Aaiye, aaiye.
Kabir: Bhaiya, main wahi Kabir hoon.
Tiwari: Wahi Kabir se main ID maangta tha. AIR 1 se kaun maange?

Kabir: Yeh banner utaar kyun rahe ho?
Tiwari: Upar se order hai. Leak ki khabar hai, “imaandaari” wala hissa utaar do.
Kabir: Aur mera photo?
Tiwari: Woh rahega. Admission chalu hai.

@repeat
Tiwari: Teesri baar. Ab ID nahi, attendance lagaunga.
```

### street:4 · Aman, student with the phone

Replaces the shared `student` lines. Prompt: "Talk to Aman". Kabir's evening batch, always mid-video. Stands facing Neha.

```text
@1
Kabir: Padh raha hai ya reel dekh raha hai?
Aman: Motivation video. “Phone band karo aur padho.”
Kabir: Toh band kar.
Aman: Poora toh hone de. Chaalis minute ka hai.

Aman: Bhai, mock mein kitne aaye?
Kabir: Tere?
Aman: Pehle maine poochha tha.
Kabir: Aur main pehle bhaag raha hoon.

Aman: Rotation wala chapter samjha dega? Tujhe aata hai na?
Kabir: Utna hi jitna tujhe.
Aman: Yaani humein ek teacher chahiye.

@2
Aman: Friday shaam tu kahan tha? Group mein sab poochh rahe the.
Kabir: Chai pe.
Aman: Do ghante ki chai? Cup tha ya baalti?

@2 sat
Aman: Discussion mein chalega? Sir har galti naam le ke bataayenge.
Kabir: Mera naam sabse lamba chalega.
Aman: Isiliye bola. Tere peeche baithunga, meri baari nahi aayegi.

@3
Aman: Bhai, timetable banaya hai. Dekh.
Kabir: Isme Sunday shaam “masti” likha hai.
Aman: Haan. Maine usme timetable banaya.

Kabir: Aman, koi cheez kisi ke liye lani ho aur woh na bataaye kya hai, toh?
Aman: Gift hai?
Kabir: …Shayad.
Aman: Toh mat poochh. Surprise kharab ho jaayega.

@4
Aman: Tu bhi jaag raha hai? Main toh doubt group mein hoon.
Kabir: Doubt solve hua?
Aman: Doubt yeh hai ki group mein padh kaun raha hai. Ab tak nahi pata chala.

@5 night
Aman: Kal exam hai, bhai. Mera phone chhupa de kahin.
Kabir: Tera phone tere haath mein hai.
Aman: Haan, torch ke liye. Andhere mein chhupayega kaise?

Aman: Ek important question bata de, bas ek.
Kabir: Mujhe kya pata kya aayega.
Aman: Gussa kyun ho raha hai? Main toh guess maang raha tha.

@5 exam
Aman: Kuch yaad nahi aa raha. Tujhe?
Kabir: Sab.
Aman: Sab? Yaar, aise mazaak subah subah mat kiya kar.

@5 results
Aman: Bhai. Thirty-eight se AIR 1. Kaunsa app use kiya?
Kabir: Koi app nahi.
Aman: Theek hai, mat bata. Topper yahi bolte hain.

Kabir: Tera kaisa raha?
Aman: Chhod. Ab toh sab bol rahe hain exam dobara hoga.
Kabir: Phir se dega?
Aman: Dena padega. Jisne paper churaya, usne kaunsa meri fees bharni hai.

@repeat
Aman: Bhai, video pause karta hoon, tu aata hai. Play karta hoon, tu aata hai.
```

### street:5 · Neha, student with the backpack

Existing key `student-strap`. Prompt: "Talk to Neha". Evening batch. Carries every book every day and is a little too observant.

```text
@1
Kabir: Itna bhaari bag? Andar kya hai?
Neha: Poora syllabus.
Kabir: Dimaag mein?
Neha: Dimaag mein jagah hoti toh bag kyun uthaati?

Neha: Kabir, class shuru ho gayi kya?
Kabir: Pata nahi. Main toh jaa raha hoon.
Neha: Shirt badal ke? Class se zyada tayyari lag rahi hai.

Neha: Tujhe pata hai maine har chapter ka sticky note banaya hai?
Kabir: Phir revise karna aasaan hoga.
Neha: Haan, bas ab sticky notes ka index banana hai.

@2
Neha: Aaj tu khush hai. Mock ke baad khush? Kya chhupa raha hai?
Kabir: Kuch nahi. Achhi neend aayi.
Neha: Jhooth. Is gali mein kisi ko achhi neend nahi aati.

@2 sun
Neha: Red pen kyun le ke ghoom raha hai?
Kabir: Paper check karwana hai.
Neha: Apni galtiyon ke liye apna pen? Sanskaari ladka hai tu.

@3
Neha: Tera bag bhi khula hai aur muh bhi utra hua hai. Kya hua?
Kabir: Zip tooti hai bas.
Neha: Zip ka poochha hi nahi tha.

Kabir: Neha, tu kabhi kisi se aisa favour leti hai jo lena nahi chahiye?
Neha: Ek baar notes maange the. Badle mein uski poori assignment likhi.
Kabir: Phir?
Neha: Phir favour lena chhod diya. Sasta padta hai.

@4
Neha: Tu yahan? Main toh library se nikli hoon.
Kabir: Main… library jaa raha tha.
Neha: Library udhar hai, Kabir.

@5 night
Neha: Last revision chal rahi hai. Kuch poochhna hai toh poochh le.
Kabir: Nahi. Sab ho gaya.
Neha: Sab kisi ka nahi hota. Mujhe bhi bol raha hai ya khud ko?

Kabir: Bag aaj bhi poora bhara hai?
Neha: Aaj aakhri baar. Kal sirf pen le jaana hai. Ajeeb halka lagega.

@5 exam
Neha: Ek baar sun le. Friction mein normal force pehle.
Kabir: Haan. N equals mg cos theta.
Neha: Arre waah. Tujhe toh aata tha. Phir ghabra kyun raha tha?

@5 results
Neha: Congrats. Ek baat poochhun?
Kabir: Poochh.
Neha: Tune pehle question pe kitna time lagaya tha?
Kabir: …Yaad nahi.
Neha: Mujhe yaad hai. Hum sabko yaad rehta hai.

Kabir: Ghar jaa rahi hai?
Neha: Nahi. Sab bol rahe hain exam dobara hoga. Bag phir se bhar rahi hoon.

@repeat
Neha: Kuch bolna hai toh bol de, Kabir. Baar baar aa ke mausam mat bata.
```

### street:6 · Saxena uncle, out for a walk

**This is the man wrongly labelled "chai seller".** New role `walker-saxena`. Prompt: "Talk to Saxena uncle". Retired, walks laps of the street in front of the coaching centre, gives rank advice nobody asked for. He stops the boy, so he usually opens.

```text
@1
Saxena: Beta, kaunsa batch?
Kabir: Shaam wala, uncle.
Saxena: Mera bhatija bhi yahin tha. Aajkal naukri dhoondh raha hai. Padhai mein bahut achha tha.

Kabir: Uncle, aap yahan roz chakkar lagaate hain?
Saxena: Das chakkar. Doctor ne bola tension se door raho.
Kabir: Aur aap coaching ke saamne chal rahe hain?
Saxena: Haan. Apni kam lagne lagti hai.

Saxena: Kitne ghante padhte ho?
Kabir: Chhe.
Saxena: Hamare zamaane mein solah padhte the.
Kabir: Phir kya bane, uncle?
Saxena: Thak gaye.

@2
Saxena: Mock ka suna. Dekho beta, number sab kuch nahi hota.
Kabir: Thank you, uncle.
Saxena: Rank hoti hai.

Kabir: Uncle, aaj chakkar ulta kyun?
Saxena: Seedha chal ke ghutna theek nahi hua. Coaching ka tareeka hai, wahi cheez ulti taraf se dobara.

@3
Saxena: Shaam ko akele ghoom rahe ho. Koi pareshani?
Kabir: Nahi uncle, ek kaam se jaa raha hoon.
Saxena: Kaam achha hai. Bas itna yaad rakho, jisme likha-padhi na ho, usme main kabhi nahi pada.
Kabir: Kyun?
Saxena: Baad mein sab kehte hain, humne toh kuch bola hi nahi tha.

@4
Saxena: Arre! Dara diya. Itni raat ko kaun ghoomta hai?
Kabir: Aap bhi toh ghoom rahe hain, uncle.
Saxena: Mujhe neend nahi aati, retired hoon. Tumhari umar mein neend nahi aati toh wajah hoti hai.

@5 night
Saxena: Kal exam? Ek mantra deta hoon. Jo nahi aata, chhod do.
Kabir: Aur jo sab aata ho?
Saxena: Aisa kisi ke saath nahi hota, beta.

@5 exam
Saxena: Aaj dahi-cheeni khaayi?
Kabir: Haan, uncle.
Saxena: Bas, ab sab upar wale ke haath mein hai. Aur thoda checking wale ke.

@5 results
Saxena: AIR 1! Maine pehle din bola tha na, tum mein baat hai?
Kabir: Aapne bola tha number sab kuch nahi hota.
Saxena: Haan, rank hoti hai. Dekha, dono sahi nikle.

Saxena: Khabar dekhi? Kehte hain andar ka aadmi tha.
Kabir: Ho sakta hai galat aadmi ho, uncle.
Saxena: TV pe naam aa gaya, beta. Ab sahi-galat mein kaun padta hai.

@repeat
Saxena: Beta, mere chakkar ginti se chalte hain. Tumhari wajah se teesra do baar ho gaya.
```

---

## Vijay Nagar, Kabir's lane

### basti:0 · Bharose bhaiya, lane shopkeeper

Existing key `basti:shopkeeper`. Prompt: "Talk to Bharose bhaiya". Ram Bharose Kirana, whose board says credit comes tomorrow. Knows Kabir by name and by balance.

```text
@1
Bharose: Kabir, teen din ka doodh aur do biscuit baaki hai.
Kabir: Bhaiya, kal pakka.
Bharose: Board pe bhi yahi likha hai. “Udhaar kal milega.” Main kal pe hi chal raha hoon.

Kabir: Bhaiya, ek mint dena. Jaldi.
Bharose: Mint? Roz toh tu anda-bread leta hai. Kaun hai?
Kabir: Koi nahi. Mint hi hai bas.
Bharose: Do rakh le. Ek nervous wali.

Bharose: PG mein paani aa gaya?
Kabir: Chhe se saat aata hai. Main saade saat uthta hoon.
Bharose: Phir toh tera nahaana bhi dropper hai. Har saal agle saal.

@2
Bharose: Kal raat tu seedhi pe muskura raha tha. Phone pe kaun tha?
Kabir: Manu.
Bharose: Manu pe koi aise nahi muskurata.

@2 sun
Kabir: Bhaiya, kisi ke ghar le jaane ke liye kuch achha?
Bharose: Yeh biscuit. Dabba bada hai, andar kam hai.
Kabir: Coaching ne banaya hai kya?

@3
Bharose: Shaam ka doodh le jaa, phat jaayega.
Kabir: Abhi nahi, bhaiya. Der se lautunga.
Bharose: Gate gyaarah baje band hota hai. Landlady ko bol diya?
Kabir: Nahi.
Bharose: Phir kuch aur bhi soch ke rakh. Sach chhota lagega.

@4
Bharose: Kapdon pe itni dhool? Kahan gira?
Kabir: Seedhi pe.
Bharose: PG ki seedhi Sharda ji din mein do baar dhulwaati hain.

Kabir: Bhaiya, tape milega? Chipkane wala.
Bharose: Chart ke liye?
Kabir: Haan. Chart ke liye.
Bharose: Paanch rupaye. Is baar cash. Tera chehra udhaar wala lag raha hai.

@5 night
Bharose: Kal paper hai na? Yeh le, bada wala biscuit packet.
Kabir: Khaate mein likh dena.
Bharose: Nahi likhunga. Raat bhar padhne wale se main hisaab nahi karta.

Bharose: Light subah tak jalti hai tere kamre ki. Kitna padhega?
Kabir: Bas ek aur baar dekhna hai.
Bharose: Ek baar se ho jaata toh yeh gali khaali hoti.

@5 exam
Bharose: Khaali pet mat ja. Kela le.
Kabir: Bhook nahi hai, bhaiya.
Bharose: Toh pen ki tarah pocket mein rakh. Kaam aaye na aaye, tasalli rahegi.

@5 results
Bharose: Meri dukaan se AIR 1 nikla! Tera poora khaata maaf.
Kabir: Nahi bhaiya. Poora likh ke do.
Bharose: Pagal hai? Log maafi maangte hain, tu bill maang raha hai?

Kabir: Bhaiya, ghar se koi aaya tha mujhe dhoondhne?
Bharose: Nahi. Par do coaching wale aaye the. Dono bole, ladka hamara hai.

@repeat
Bharose: Beta, kuch lena nahi hai toh bhi aa sakta hai. Par shutter pe mat tik, girta hai.
```

### basti:1 · Vicky, PG neighbour

Replaces the shared `student` lines here. Prompt: "Talk to Vicky". Stands outside Shiv Kuti PG on the phone to home. Third attempt, unofficial expert on everything except passing.

```text
@1
Kabir: Ghar pe baat ho gayi?
Vicky: Haan. Maine bola sab badhiya.
Kabir: Aur sach mein?
Vicky: Unhone bhi bola sab badhiya. Hisaab barabar.

Vicky: Kabir, mock ka print tere kamre mein laga hai na? “Ghar par baat karao” likha hai uspe.
Kabir: Tu mere kamre mein kab gaya?
Vicky: Charger lene. Number ke liye sorry, bhai.

@2
Vicky: Shirt press ki? Is PG mein? Kisne maara?
Kabir: Kisi se milna hai.
Vicky: Bhai, meri perfume le ja. Bas ek baar. Mehngi hai, teen saal se chal rahi hai.

Kabir: Vicky, jab pehla attempt tha tab kaisa lagta tha?
Vicky: Jaise yahan do mahine rehna hai.
Kabir: Aur ab?
Vicky: Ab naye ladke mujhse chaabi maangte hain.

@3
Vicky: Khaana aa gaya hai. Mess ki daal aaj dikh rahi hai.
Kabir: Tu kha le. Mujhe nikalna hai.
Vicky: Sunday raat ko? Ladki hai ya library?
Kabir: Dono hoti toh bata deta.

@4
Vicky: Gate se mat aa, aunty jaag rahi hai. Peeche se aa.
Kabir: Tujhe kaise pata main bahar tha?
Vicky: Tere joote nahi the. Aur teri light jal rahi thi. Chor ulta karte hain.

@5 night
Vicky: Kal ke baad main ghar jaa raha hoon. Pass ya fail.
Kabir: Pakka?
Vicky: Haan. Har saal pakka hota hai.

Vicky: Sun, kuch achha sa “most important” ho toh de de.
Kabir: Mere paas kuch nahi hai, yaar.
Vicky: Arre, mazaak tha. Tu toh aise bola jaise talaashi le raha hoon.

@5 exam
Vicky: Soya nahi na? Main bhi nahi. Chal, raaste mein so lenge.
Kabir: Tu chal. Main aata hoon.
Vicky: Admit card pakad. Table pe chhod diya tha tune.

@5 results
Vicky: Bhai! Deewar ke us paar AIR 1 sota tha. Aur main kharraaton pe maarta tha.
Kabir: Tera kya hua?
Vicky: Chhod. Aaj tera din hai.

Kabir: Ghar nahi gaya?
Vicky: Exam dobara hua toh? Maine ticket cancel kar di. Aadha paisa kat gaya.
Kabir: …Sorry.
Vicky: Tu kyun sorry bol raha hai?

@repeat
Vicky: Bhai, main yahin hoon. Chautha saal bhi yahin hoon. Aaram se baat kar.
```

### The seven doors

`src/doors.js`, IDs `basti:<door>`. Kabir's knock is already his opening move, so **the resident always speaks first**, from behind the door. Levels are the existing mood: `@knock1` is the first knock, `@knock2` and `@knock3` are repeats before she cools down, and `@knock4` is shouted through a door that stays shut. The one resident model is a woman, so all seven speakers are women.

`@knock1 night` replaces `@knock1` in chapters 3, 4 and `@5 night`. `@knock1 results` replaces it at `@5 results`. The other levels work at any hour.

#### north-yellow · Kamla aunty, waiting for a tiffin box

```text
@knock1
Kamla: Kaun? Tiffin laaye ho?
Kabir: Nahi aunty, main PG wala Kabir hoon.
Kamla: Toh mera dabba kahan hai? PG ke ladke hi le gaye the.

@knock2
Kamla: Dabba mil gaya?
Kabir: Abhi nahi, aunty.
Kamla: Phir khatkhataya kyun? Khushkhabri dene aate hain, khabar poochhne nahi.

@knock3
Kamla: Beta, teesri baar aaye ho aur teeno baar khaali haath.
Kabir: Main dhoondh ke laata hoon, aunty.
Kamla: Steel ka hai. Dhakkan pe “Kamla” likha hai. Jao.

@knock4
Kamla: Ab bina dabbe ke khatkhataya toh PG ka number mere paas hai!

@knock1 night
Kamla: Kaun hai itni raat ko? Dabba laaye ho?
Kabir: Nahi aunty, sorry. Galat darwaaza.
Kamla: Dabba wapas karne ka time nahi, darwaaza bhoolne ka time hai. Jao, so jao.

@knock1 results
Kamla: Arre, topper beta! Mithai khaoge?
Kabir: Nahi aunty. Bas yeh bolne aaya tha ki dabba nahi mila.
Kamla: Chhodo dabba. Ab bolungi AIR 1 le gaya.
```

#### north-blue · Meena ji, room to let

Her sheet on the wall offers one room, one window and half a sun for free.

```text
@knock1
Meena: Haan, kamra dekhna hai?
Kabir: Bas poochhna tha, kitne ka hai?
Meena: Saade chaar hazaar. Khidki ek hai, aadha sooraj muft.
Kabir: Aur baaki aadha?
Meena: Saamne wali building le jaati hai.

@knock2
Meena: Soch liya? Advance laaye?
Kabir: Abhi soch raha hoon.
Meena: Sochne ka kiraya nahi lagta, par darwaaze ka kabza ghis raha hai.

@knock3
Meena: Lena hai ya roz darshan karna hai?
Kabir: Aunty, kamra shaant hai na?
Meena: Tum aane se pehle tak tha.

@knock4
Meena: Kamra gaya! Kisi shaant ladke ko de diya!

@knock1 night
Meena: Raat ko kamra dekhne kaun aata hai?
Kabir: Sorry, main… sooraj check karne aaya tha.
Meena: Subah aana. Aadha hi milega, par milega.

@knock1 results
Meena: Tum wahi ho na, number ek? Ek photo is kamre mein khichwa lo.
Kabir: Par main yahan kabhi raha hi nahi.
Meena: Coaching walon ne poochha tha kya?
```

#### south-green · Jyoti ma'am, home tuition

Her board says study first, fees later, with a star on it.

```text
@knock1
Jyoti: Tuition ke liye? Class chhe se barah tak hai.
Kabir: Ma'am, mera wala usse aage ka hai.
Jyoti: Aage ka sab peeche se hi aata hai. Saat ka pahaada sunao.
Kabir: …Main baad mein aata hoon.

@knock2
Jyoti: Pahaada yaad ho gaya?
Kabir: Saat chhakka bayaalis.
Jyoti: Waah. Ab chaudah baar poora likh ke laao.

@knock3
Jyoti: Likh ke laaye?
Kabir: Nahi, ma'am.
Jyoti: Toh class ke bahar khade raho. Ho toh pehle se hi.

@knock4
Jyoti: Class chal rahi hai! Ab fees pehle, padhai baad mein!

@knock1 night
Jyoti: Kaun? Itni raat ko doubt aaya hai?
Kabir: Ji… chhota sa.
Jyoti: Raat ke doubt sach ke hote hain. Subah chhe baje aana, tab bhi hua toh dekhenge.

@knock1 results
Jyoti: Kabir! AIR 1! Dekho, saat ka pahaada kaam aaya na?
Kabir: Ji, ma'am.
Jyoti: Bachchon ko aa ke batana ki mehnat se hota hai.
Kabir: Ma'am, unhe aap hi bataiye. Aapki baat sach lagegi.
```

#### south-pink · Sudha aunty, Bunty's mother

Her son Bunty, 24, is on his fifth attempt and is never at the door.

```text
@knock1
Sudha: Dheere khatkhatao. Bunty padh raha hai.
Kabir: Sorry, aunty. Kaunsa saal hai uska?
Sudha: Paanchva. Is baar light subah chaar baje tak jalti hai.
Kabir: Aunty, mere kamre ki bhi jalti hai. Main so jaata hoon.

@knock2
Sudha: Ab kya hua?
Kabir: Bunty bhaiya se notes mil sakte hain?
Sudha: Notes uske paas nahi hain. Uske paas paanch saal ka tajurba hai.

@knock3
Sudha: Beta, tum usko disturb kar rahe ho ya main tumhe?
Kabir: Main nikalta hoon, aunty.
Sudha: Haan. Aur chappal ghaseet ke mat chalna.

@knock4
Sudha: Bunty ka concentration toot gaya! Ab yeh saal tumhare naam!

@knock1 night
Sudha: Shhh. Kaun hai?
Kabir: PG wala Kabir. Bunty bhaiya jaag rahe hain?
Sudha: Haan. Unke kamre se hansne ki awaaz aa rahi hai. Comedy chapter hoga.

@knock1 results
Sudha: Tum pehli baar mein AIR 1 le aaye?
Kabir: Haan, aunty.
Sudha: Bunty ko mat batana. Woh abhi khaana kha raha hai.
```

#### south-steel · Pushpa ji, the neighbour who is watching

Lives behind the notice that says your neighbour can see you littering.

```text
@knock1
Pushpa: Haan, dekh rahi thi. Gali mein do baar upar-neeche gaye ho.
Kabir: Main toh bas raasta dhoondh raha tha.
Pushpa: Tum yahin rehte ho, beta.

@knock2
Pushpa: Pichhli baar darwaaza kholne mein gyaarah second lage the. Is baar chhe. Ab bolo.
Kabir: Aap ginti hain?
Pushpa: Koi toh gine.

@knock3
Pushpa: Main copy mein likh rahi hoon. “Teesri baar. Phir bhi koi kaam nahi.”
Kabir: Copy mein kyun?
Pushpa: Kal ko kuch hua toh sab mere paas hi aate hain.

@knock4
Pushpa: Darwaaza nahi khulega! Khidki se sab dikh raha hai!

@knock1 night
Pushpa: Darwaaza khatkhatane ki zaroorat nahi thi. Aate hue dekh liya tha.
Kabir: Is waqt bhi?
Pushpa: Din mein toh sab dekhte hain. Kaam raat ka hai.

@knock1 results
Pushpa: Badhai ho. Exam se pehle wali raat bahut der se laute the tum.
Kabir: Padh raha tha, aunty.
Pushpa: Bahar?
Kabir: …Chal-chal ke yaad karta hoon.
```

#### east-flat · Sharda aunty, Shiv Kuti PG

The landlady. Her board sets the rules: studious boys only, water from six to seven, rent by the first.

```text
@knock1
Sharda: Kiraya laaye ho?
Kabir: Aunty, ek tareekh tak dena hota hai.
Sharda: Tareekh main yaad rakhti hoon. Tum kiraya yaad rakho.

@knock2
Sharda: Ab kya? Paani nahi aa raha?
Kabir: Haan, saat baje band ho gaya.
Sharda: Board pe likha hai, chhe se saat. Paani bhi padhne wala hai, time pe aata hai.

@knock3
Sharda: Beta, board pe “sirf padhne wale ladke” likha hai. Khatkhatane wale nahi.
Kabir: Ji, aunty. Kamre mein jaa raha hoon.
Sharda: Aur fan band karke nikla karo.

@knock4
Sharda: Ab kholungi toh seedha kiraya badhaungi!

@knock1 night
Sharda: Kaun hai? Gate ka time ho gaya.
Kabir: Kabir hoon, aunty. Library mein der ho gayi.
Sharda: Library mein itni dhool hoti hai? Haath-muh dho ke upar jaana.

@knock1 results
Sharda: Kabir beta! Kal se board badal raha hai. “AIR 1 wala PG.”
Kabir: Aunty, please mat badaliye.
Sharda: Kiraya bhi badal raha hai. Tumhara nahi. Naye walon ka.
```

#### east-tin · Savitri kaki, keeper of the prize rooster

The mohalla cricket cup pays one rooster and a trophy. The rooster lives here until the final, which keeps moving.

```text
@knock1
Savitri: Dheere! Murga abhi soya hai.
Kabir: Aapne murga paala hai?
Savitri: Paala nahi hai. Cricket cup ka inaam hai. Main bas sambhaal rahi hoon.

@knock2
Savitri: Lo, utha diya na? Ab yeh poori gali ko bataayega.
Kabir: Sorry, kaki. Kis waqt uthta hai?
Savitri: Chaar tees. Tum logon ka timetable isne hi dekha hai.

@knock3
Savitri: Team mein khelna hai?
Kabir: Mera score zero, zero hai, kaki.
Savitri: Phir khatkhatao mat. Murga jeetne walon ko hi pehchaanta hai.

@knock4
Savitri: Ab jhaanka toh murga khol dungi!

@knock1 night
Savitri: Kaun? Murga churane aaye ho?
Kabir: Nahi kaki! Bilkul nahi.
Savitri: Itni jaldi mana kiya. Chor nahi ho, par kuch toh ho.

@knock1 results
Savitri: Suna tum pehle number pe aaye. Inaam kya mila?
Kabir: Poster laga hai, kaki.
Savitri: Bas poster? Hamare yahan murga milta hai.
```

---

## Station Road

### road:0 · Deepak, form filler

Replaces the shared `student` lines. Prompt: "Talk to Deepak". By the tea stall at the west end, filling forms for every exam in the country.

```text
@1
Kabir: Kaunsa form bhar raha hai?
Deepak: Naam nahi pata. Last date aaj hai, toh bhar raha hoon.

Deepak: Bhai, “father's dream” wala column kahan hai?
Kabir: Aisa column hota hi nahi.
Deepak: Toh yeh form adhoora hai.

@2
Kabir: Kitne form bhar chuka hai?
Deepak: Gyaarah. Ek mein galti se forest guard select ho gaya tha.
Kabir: Gaya nahi?
Deepak: Nahi. Us din doosra exam tha.

@2 sun
Deepak: Tu idhar? Margin wale toh is taraf nahi aate.
Kabir: Kisi ke ghar jaana hai.
Deepak: Is line mein sab ghar bade hain. Apni chappal dekh ke ghanti bajana.

@3
Deepak: Form fees saat sau, photo pachaas, aur aakhir mein “server down”.
Kabir: Phir kya karega?
Deepak: Chai peeyunga. Server ke upar bhi koi baithta hoga, usko bhi chai pasand hogi.

@4
Kabir: Abhi tak yahin ho?
Deepak: Raat ko server khaali rehta hai. Tu kyun jaag raha hai?
Kabir: Mera bhi… raat ko kaam jaldi hota hai.

@5 night
Deepak: Kal Sanjeevani hai, parson railway, narson bank.
Kabir: Padhega kab?
Deepak: Train mein. Isliye har centre door ka bharta hoon.

@5 exam
Deepak: Admit card pe photo meri hai, sign meri hai. Phir bhi darr kyun lagta hai?
Kabir: Kyunki naam bhi tera hai.

@5 results
Deepak: Exam dobara hua toh form bhi dobara. Saat sau aur.
Kabir: Fees wapas nahi karenge?
Deepak: Karenge. Uska bhi ek form hai.

Kabir: Gussa nahi aata?
Deepak: Aata hai. Par gusse ka column bhi nahi hai.

@repeat
Deepak: Bhai, ek minute. OTP aa raha hai. Do saal se aa raha hai.
```

### road:1 · Pooja, checking out the exam hall

Replaces the backpack lines here. Prompt: "Talk to Pooja". Stands by the hall gate days early to learn the route.

```text
@1
Kabir: Exam toh Mangalwaar ko hai. Abhi se centre pe?
Pooja: Raasta yaad kar rahi hoon. Pichhli baar syllabus yaad tha, centre nahi mila.

Pooja: Yahan se gate tak ek sau bees kadam hain.
Kabir: Gin liye?
Pooja: Do baar. Doosri baar ek sau bais the. Ab tension ho rahi hai.

@2
Pooja: Tera centre bhi yahi hai?
Kabir: Haan, hall do.
Pooja: Toh dekh le, deewar pe likha hai “imaandaari sarvottam neeti hai”. Neeche CCTV laga hai.

Kabir: Roz aati ho yahan?
Pooja: Haan. Chowkidar ab mujhe staff samajhta hai. Kal chaabi de raha tha.

@3
Pooja: Andhera ho raha hai. Main toh bas shaam ka traffic dekhne aayi thi.
Kabir: Exam subah nau baje hai.
Pooja: Aur agar us din andhera ho gaya toh?

@4
Pooja: Tu bhi raat ko practice karne aaya hai?
Kabir: Kis cheez ki?
Pooja: Aane ki. Raat ko aa sake toh subah toh aa hi jaayega.

@5 night
Pooja: Kal is waqt sab khatam ho chuka hoga.
Kabir: Haan. Sab.
Pooja: Tune aise kyun bola, jaise kuch aur khatam ho raha ho?

@5 exam
Pooja: Aaj sau aath kadam. Jaldi aa gayi main.
Kabir: Kadam kam kaise ho gaye?
Pooja: Darr mein lambe lambe chali.

@5 results
Kabir: Tera paper kaisa gaya tha?
Pooja: Bahut achha. Pehli baar.
Kabir: Phir toh…
Pooja: Phir kya. Ab bol rahe hain woh wala gina hi nahi jaayega.

Pooja: Tu AIR 1 hai na? Ek kaam kar. Dobara hua toh is baar mere saath aana.
Kabir: Kyun?
Pooja: Raasta mujhe pata hai. Answer tujhe.

@repeat
Pooja: Ginti bhula di tune. Ab phir se gate se shuru karna padega.
```

### road:2 · Mishra ji, out for a walk

**Second mislabelled walker:** he has no role and falls through to the generic shopkeeper, who asks what you want to buy. New role `walker-mishra`. Prompt: "Talk to Mishra ji". Retired clerk on the pavement between the shops, reads every sign and every face.

```text
@1
Mishra: Beta, time kya hua?
Kabir: Paanch bajne wale hain.
Mishra: Station ki ghadi mein hamesha saade gyaarah hota hai. Isiliye koi train late nahi hui.

Kabir: Uncle, Chai Point kis taraf padega?
Mishra: Wapas coaching gali mein. Bhookhe chehron ke peeche peeche chale jao.

@2
Kabir: Uncle, aap har board padhte hain?
Mishra: Muft ka akhbaar hai, beta. Jhooth bhi bade akshar mein likhte hain.

@2 sun
Mishra: Haath mein kaagaz aur pen. Interview hai?
Kabir: Nahi uncle, doubt poochhne jaa raha hoon.
Mishra: Meri shaadi bhi ek doubt se shuru hui thi. Aaj tak clear nahi hua.

@3
Mishra: Us building ki taraf mat jaana. Chaar saal se ban rahi hai.
Kabir: Kaun bana raha hai?
Mishra: Yahi toh nahi pata. Mazdoor kam, mehmaan zyada aate hain.

Kabir: Uncle, is road pe raat ko koi rehta hai?
Mishra: Kutte, chowkidar aur main. Teeno ek doosre ko jaante hain. Tum naye ho.

@4
Mishra: Tum phir? Shaam ko bhi dekha tha.
Kabir: Ji… bas tehal raha hoon.
Mishra: Tehalne wala deewar ke saath saath nahi chalta, beta. Beech mein chalo, dhool kam lagegi.

@5 night
Mishra: Exam office ki batti raat bhar jalti hai. Kaun kaam karta hai itna?
Kabir: Guard honge.
Mishra: Maine tees saal sarkari daftar mein kaam kiya hai. Raat ki batti ka bill aata hai, kaam nahi.

@5 exam
Mishra: Aaj sadak pe sab ladke-ladkiyan chup hain.
Kabir: Exam hai, uncle.
Mishra: Pata hai. Shor toh coaching ke poster machaate hain.

@5 results
Mishra: Akhbaar mein likha hai, register mein ek hi naam tha.
Kabir: Ek naam se sab saabit ho jaata hai?
Mishra: Daftar mein, beta, jo sign karta hai wahi fasta hai. Jo nahi karta, uski promotion hoti hai.

Mishra: Tumhari photo dekhi. Muskura kyun nahi rahe the?
Kabir: Photographer ne jaldi kheench li, uncle.
Mishra: Achha. Mujhe laga tum jaldi mein the.

@repeat
Mishra: Beta, saath chalna hai toh chalo. Rukoge toh mera ghutna bhi ruk jaata hai.
```

### road:3 · Constable Dubey, at the crossing

Existing key `police`. Prompt: "Talk to the constable". On duty by the station side. He stops people, so he opens.

```text
@1
Dubey: Side se chalo, bhai. Crossing hai, campus nahi.
Kabir: Sir, station udhar hai?
Dubey: Seedha. Par ghar bhaag rahe ho toh pehle ghar pe phone kar lo. Roz do pakadta hoon.

Kabir: Sir, yahan signal kab se band hai?
Dubey: Signal theek hai. Maan-ne wale band hain.

@2
Dubey: Aaj dheere chal rahe ho. Mock kharab gaya?
Kabir: Aapko kaise pata, sir?
Dubey: Jiska achha jaata hai, woh bhi side se nahi chalta.

@2 sun
Dubey: Student ho? Bag mein kya hai?
Kabir: Mock paper aur red pen.
Dubey: Jao. Itne mein koi case nahi banta.

@3
Dubey: Is taraf kahan?
Kabir: Bas, aage tak, sir.
Dubey: “Bas aage tak” bolne wale hamesha wapas bhi yahin se aate hain. Main yahin hoon.

Kabir: Sir, raat ko bhi aapki duty hai?
Dubey: Haan. Darr gaye?
Kabir: Nahi sir. Achha laga.
Dubey: Yeh aaj tak kisi ne nahi bola.

@4
Dubey: Ae, ruko. Haath pe yeh choona kahan se laga?
Kabir: Deewar se, sir. Tik ke phone dekh raha tha.
Dubey: Deewar se tikte hain, chadhte nahi. Chalo, ghar.

@5 night
Dubey: Kal exam hai na? Toh yahan kya kar rahe ho?
Kabir: Dimaag thanda kar raha hoon, sir.
Dubey: Thanda ho gaya ho toh ghar jao. Kal yahan chaar sau log garam ho ke aayenge.

@5 exam
Dubey: Exam wale is taraf! Mobile ghar chhod ke aana tha.
Kabir: Chhod diya, sir.
Dubey: Shabaash. Aaj subah se bees log ne bola chhod diya, aur unka phone baja.

@5 results
Dubey: Tum hi ho AIR 1? Haath milao.
Kabir: …Ji, sir.
Dubey: Haath thande hain. Ghabrao mat, hum toppers ko nahi pakadte.

Kabir: Sir, woh paper leak wala… usme sach mein ussi ne kiya?
Dubey: Register mein naam hai. Naam ke aage main nahi poochhta, woh upar wale poochhte hain.
Kabir: Aur upar wale?
Dubey: Woh register dekhte hain.

@repeat
Dubey: Baar baar aa rahe ho. Ya raasta bhool gaye ho ya kuch batana hai. Dono ka form hota hai.
```

### road:4 · Rocky, the student with headphones

Role from `characters.js`: has not heard a word all year. Prompt: "Talk to Rocky". Outside the news studio. He answers the question he thinks he heard, so Kabir speaks first until the one day Rocky takes them off. **The mismatch is the joke.**

```text
@1
Kabir: Bhai, class nahi jaana?
Rocky: Glass? Nahi, chashma nahi lagta mujhe.

Kabir: Kya sun raha hai?
Rocky: Haan, main bhi theek hoon. Tu bata.

@2
Kabir: Yaar, headphone utaar le ek minute.
Rocky: Nahi bhai, udhaar nahi deta.

Kabir: Lecture sun raha hai?
Rocky: Haan. Teen baar. Gaana chala ke dekha, tab samajh aaya.

@3
Kabir: Tune idhar se kisi ko bag le jaate dekha?
Rocky: Haan, tag laga hai. Original hai.

@4
Kabir: Itni raat ko yahan kya kar raha hai?
Rocky: Saat? Nahi bhai, gyaarah baj gaye hain.

@5 night
Kabir: Kal exam hai, yaad hai na?
Rocky: Naya gaana? Bhej de.

@5 exam
Kabir: Headphone andar allowed nahi hai.
Rocky: Loud? Nahi bhai, dheere hi baja raha hoon.

@5 results
Rocky: Bhai, aaj pehli baar headphone utaare. Sab leak-leak chilla rahe the.
Kabir: Ab sun raha hai toh kaisa lag raha hai?
Rocky: Kharab. Wapas laga raha hoon.

Kabir: Rocky, maine kuch galat kiya hai.
Rocky: Salad? Haan, mess mein milta hai.
Kabir: …Thanks, yaar. Aur kisi ko nahi bata paya.

@repeat
Rocky: Teesri baar kuch bola na tune? Ek din sab rewind karke sununga.
```

---

## Junkyard

### junkyard:0 · Pappu bhai, scrap dealer

Existing key `junkyard:shopkeeper`. Prompt: "Talk to Pappu bhai". His poster buys notes at ₹12 a kilo. Opens from chapter 3.

```text
@3
Pappu: Kya laaye ho? Loha, tin, raddi?
Kabir: Kuch nahi. Shamsher ji se milna hai.
Pappu: Toh idhar mat dekho. Main sirf woh cheez tolta hoon jo taraazu pe chadhti hai.

Kabir: Notes ka kya bhaav hai?
Pappu: Barah rupaye kilo. Topper ke bhi, fail ke bhi.
Kabir: Topper ke zyada nahi?
Pappu: Raddi mein sab ek rank pe hote hain.

Pappu: Bheja kisne? Coaching wale ho?
Kabir: Haan, Margin.
Pappu: Exam ke baad aana. Tum logon ke yahan se do tempo nikalte hain.

@4
Kabir: Bhai, Shamsher ji kamre mein hain?
Pappu: Maine kisi ko nahi dekha. Tumhe bhi nahi.

Pappu: Dhyaan se chalna. Raat ko lohe ki awaaz door tak jaati hai.
Kabir: Main toh kuch utha nahi raha.
Pappu: Achha hai. Yahan jo utha leta hai, wahi dhota rehta hai.

@5 night
Pappu: Aaj phir? Kabaad bechne ki umar nahi hai tumhari.
Kabir: Bas aakhri baar aaya hoon.
Pappu: Yeh line main roz kharidta hoon. Iska bhi kilo ka bhaav hai.

@5 results
Pappu: Aaj taaza maal aaya hai. Margin ke banner. Kal “214 chayan” tha, aaj raddi hai.
Kabir: Isme mera photo bhi hai?
Pappu: Hai. Mota kaagaz hai, achha tulega.

Kabir: Bhai, yeh mere notes. Kitne honge?
Pappu: Dedh kilo. Atthaarah rupaye. Sach mein bech rahe ho?
Kabir: Nahi. Rehne do. Yeh toh maine khud likhe the.

@repeat
Pappu: Kuch taulna hai toh rakho. Baatein halki hoti hain, paisa nahi banta.
```

### junkyard:1 · Shamsher, between his scenes

Shamsher has scripted scenes, marked by the story prompt. These lines play **only** when that prompt is off (`route.mode !== 'guard'`), where today he falls back to the generic "Haan ji? Kise dhoond rahe ho?". Prompt: "Talk to Shamsher". Same dry voice as the script; he never explains.

```text
@3 after the offer, before the bag
Shamsher: Haath khaali hain.
Kabir: Abhi jaa raha hoon, sir.
Shamsher: Main ghadi nahi dekhta. Darwaaza dekhta hoon.

Kabir: Sir, agar unhone pakad liya toh?
Shamsher: Toh main tujhe jaanta nahi.
Kabir: Aur agar nahi pakda toh?
Shamsher: Toh bhi abhi nahi jaanta.

@4 before the mic is planted
Shamsher: Mic jeb mein hi hai?
Kabir: Haan.
Shamsher: Jeb se main kuch nahi sun sakta.

Kabir: Sir, woh photo delete kar doge?
Shamsher: Pehle kaam kar. Phir baat kar.

@5 night
Kabir: Sir, naksha sahi hai na?
Shamsher: Deewar sahi hai. Guard apni marzi se ghoomte hain.

Shamsher: Chaal theek kar. Aise chal raha hai jaise kuch uthaya ho.
Kabir: Toh kaise chalun?
Shamsher: Jaise tankhwah kat gayi ho. Us daftar mein sab aise hi chalte hain.

@5 results
Kabir: Rao sir ko le gaye.
Shamsher: TV mere paas bhi hai.
Kabir: Unhone kuch nahi kiya tha.
Shamsher: Register ko bata.

Shamsher: Badhai ho. Number ek.
Kabir: Mujhe yeh nahi chahiye tha.
Shamsher: Kaagaz tune chuna tha. Keemat main nahi likhta.

@repeat
Shamsher: Khade rehne ka bhi kiraya hota hai.
```

---

## Unfinished building

### site:0 · Lala

Existing key `site:goon-boss`, which has one line, "Udhaar kal se band. Kal kabhi aata nahi." Keep it as the opening of the second exchange below. Kabir can only talk to him **after** the bag mission, when the place is an ordinary place again. Lala has lost the bag and does not know who took it. He never says what was in it.

```text
@3
Lala: Ae! Tu kaun hai?
Kabir: Raasta bhatak gaya, bhaiya.
Lala: Aaj sab raasta bhatak rahe hain. Mera saamaan bhi bhatak gaya.

Lala: Udhaar kal se band. Kal kabhi aata nahi.
Kabir: Maine toh kuch maanga hi nahi.
Lala: Pehli baar koi aisa aaya hai. Shak ho raha hai.

@4
Kabir: Bhaiya, yahan sab itne gusse mein kyun hain?
Lala: Ek bag gaya hai. Register mein entry hai, exit nahi.
Kabir: Register bhi rakhte ho?
Lala: Chori ka dhanda hai, beta. Hisaab toh imaandaari ka hona chahiye.

@5 night
Lala: Padhne wala lagta hai. Hisaab aata hai?
Kabir: Thoda.
Lala: Do log pehra dein, ek thela gaayab. Kitne ullu bache?
Kabir: …Teen?
Lala: Tujhe naukri chahiye kya?

@5 results
Lala: Tu TV wala AIR 1 hai na? Yahan kya kar raha hai?
Kabir: Bas guzar raha tha.
Lala: Padhe-likhe log hamesha bas guzar rahe hote hain. Phir TV pe aate hain.

Kabir: Bhaiya, aapka saamaan mila?
Lala: Nahi. Aur jisne liya, usko bhi kya mila hoga? Bag hamesha agle wale ke gale padta hai.

@repeat
Lala: Teesri baar. Drone! Iska naam likh. Kaam ka column khaali chhod.
```

### Drone, Golu and Lala during the bag mission

Mission captions, `state.line` in `src/den.js`. Kabir is hidden, so **he never answers** and nobody addresses him until he is caught. The existing opening and dinner lines stay. Each chat is in order.

```text
@chat on patrol, any time nothing else is playing
Golu: Drone, register mein mera naam kaise likha hai?
Drone: “Golu. Kaam: khada hai.”
Golu: Theek hai. Time bhi likh de.

Drone: Lala, yeh camera kaun dekhta hai?
Lala: Main.
Drone: Toh aap abhi kisko dekh rahe ho?
Lala: Tujhe. Kaam kar.

Golu: Helmet pehen ke aana zaroori hai kya? Board pe likha hai.
Drone: Board mazdooron ke liye hai.
Golu: Woh kahan hain?
Drone: Chaar saal se dhoondh rahe hain.

@suspicious, one line, guard meter above .3
Drone: Kaun hai? Naam bata, entry karni hai.
Drone: Awaaz aayi. Ya phir bhook hai.
Golu: Chutney wala? Idhar aa ja.
Golu: Billi hai toh bol, miaow.

@scrap Kabir throws scrap
Drone: Udhar kuch gira. Likh leta hoon. “Kuch gira.”
Drone: Building gir rahi hai ya ban rahi hai, samajh nahi aata.

@lost he gets away
Drone: Koi nahi hai. “Hawa” likh diya.
Golu: Kuch nahi tha. Dinner ka time ho gaya kya?

@caught one line under KAAND HO GAYA
Drone: Pakda! Spelling bata apne naam ki.
Golu: Lala, yeh chutney wala nahi hai!
Lala: Bina entry ke andar? Ab exit bhi bina entry ke nahi hogi.
```

---

## Sanjeevani exam office

### Bhola, Dilip, Gopal and Jagdish, night guards

Four patrols, `routes[0]` to `routes[3]` in the office level. Two of the names are already in `src/office-story.js`. In the connected city this mission has no guard lines at all. As above, Kabir never answers. Nobody mentions Rao, a copy or a leak.

```text
@chat on patrol
Bhola: Kal exam hai. Paper yahin hai, soch ke ajeeb lagta hai.
Dilip: Sochna hamara kaam nahi hai. Ghoomna hai.
Bhola: Ghoomte hue hi soch raha tha.

Gopal: Raat ko andar aane wale ka naam likhna hai na?
Jagdish: Haan, register mein.
Gopal: Aur agar woh bataaye hi na?
Jagdish: Toh likh de “bataya nahi”. Column khaali nahi jaana chahiye.

Dilip: Tera beta bhi kal exam de raha hai na?
Jagdish: Haan. Poochh raha tha, Papa, paper kaisa hai?
Dilip: Tune kya bola?
Jagdish: Bhaari hai. Do aadmi uthate hain.

Bhola: Yeh tube light kab se phadak rahi hai?
Dilip: Complaint di thi. Jawab aaya, file chal rahi hai.
Bhola: Light nahi chal rahi, file chal rahi hai.

@suspicious one line
Bhola: Kaun hai? Verma ji, aap ho?
Dilip: Daftar band hai. Kal dus baje aana, form le ke.
Gopal: Chooha hai toh bhaag ja. Aadmi hai toh register mein sign kar.
Jagdish: Koi hai kya? Nahi hai toh bhi bata do.

@copier the photocopier runs
Gopal: Photocopier apne aap chal raha hai?
Jagdish: Sarkari machine hai. Apne aap band hota hai, chalta nahi.

@lost he gets away
Bhola: Koi nahi. Umar ho gayi hai meri.
Dilip: Hawa thi. Khidki ki complaint bhi di thi.
Gopal: Khaali hai. Likh deta hoon, “khaali tha”.

@caught one line under KAAND HO GAYA
Bhola: Ruko! Yeh visitor time nahi hai!
Dilip: Haath upar. Aur form kahan hai?
Gopal: Pakad liya! Ab register mein kya likhun?
Jagdish: Beta, exam kal hai. Ek raat toh ruk jaata.
```

---

## Exam hall

Opens at `@5 exam` in the separate-places mode, and stays open after the results.

### hall:0 · Pathak sir, invigilator

Existing key `hall:shopkeeper`. Prompt: "Talk to the invigilator". His name is on the duty list on the wall. He walks the rows and speaks first. His scripted instructions stay in `src/exam-morning.js`.

```text
@5 exam
Pathak: Admit card haath mein. Himmat bhi.
Kabir: Sir, seat pandrah kis taraf hai?
Pathak: Chaudah ke baad. Yahi aaj ka sabse aasaan sawaal tha.

Kabir: Sir, aap kitne saal se duty kar rahe hain?
Pathak: Chhabbis. Har trick do baar dekhi hai.
Kabir: Aur koi aisa jo pakda nahi gaya?
Pathak: Usko maine dekha nahi. Par usne khud ko dekha hoga.

Pathak: Jeb mein kya hai?
Kabir: Rumaal, sir.
Pathak: Paseena abhi se? Paper toh aaya bhi nahi.

@5 results
Pathak: Seat pandrah. Aap bahut shaant baithe the.
Kabir: Yaad hai aapko, sir?
Pathak: Jo ladka paper palatne se pehle likhna shuru kar de, woh yaad rehta hai.

Kabir: Sir, kya yeh exam dobara hoga?
Pathak: Abhi sirf charcha hai. Notice aayega, phir notice ka sudhaar aayega.
Kabir: Aur jinhone mehnat ki thi?
Pathak: Notice mein unka column nahi hota.

@repeat
Pathak: Baat kam. Yeh hall hai, chai ki dukaan nahi.
```

### hall:1 · Shreya, last look at the notes

Replaces the backpack lines here. Prompt: "Talk to Shreya". On the veranda by the bag shelf, facing Ankit.

```text
@5 exam
Shreya: Mat poochhna kuch. Jo yaad hai, woh bhi chala jaayega.
Kabir: Main toh bas bag rakhne aaya tha.
Shreya: Bag! Dekha, bag rakhna bhi bhool gayi thi.

Kabir: Aakhri panna kaunsa hai?
Shreya: Jo kabhi nahi aata.
Kabir: Phir kyun padh rahi ho?
Shreya: Kyunki jis din chhodungi, ussi din aayega.

@5 results
Shreya: Paanch baje uthke aati thi main. Saat mahine.
Kabir: Mujhe pata hai kaisa lagta hai.
Shreya: Nahi. Tujhe AIR 1 pata hai kaisa lagta hai.

Kabir: Phir se degi?
Shreya: Haan. Notes sambhaal ke rakhe hain. Iss baar bag rakhna nahi bhoolungi.

@repeat
Shreya: Please, Kabir. Teen minute. Bas ek formula aur.
```

### hall:2 · Ankit, already defeated

Replaces the shared `student` lines here. Prompt: "Talk to Ankit".

```text
@5 exam
Kabir: Tayyari kaisi hai?
Ankit: Pen do hain.
Kabir: Padhai ki poochh raha hoon.
Ankit: Main bhi wahi bata raha hoon.

Ankit: Agar sab C bhar doon toh kitne aayenge?
Kabir: Pata nahi. Pachaas ke aas-paas?
Ankit: Chal, mock se toh zyada hai.

@5 results
Ankit: Maine sach mein sab C bhara tha.
Kabir: Phir?
Ankit: Rank teri wali nahi aayi. Par raat ko neend aayi.

Kabir: Dobara hua toh kya karega?
Ankit: Is baar B. Badlaav zaroori hai.

@repeat
Ankit: Bhai, mujhse mat poochh. Mujhse toh mere gharwale bhi nahi poochhte.
```

### hall:3 · Varun, no headphones today

Replaces the shared `student` lines here. Prompt: "Talk to Varun". Same look as Rocky, but he can hear, and hates it.

```text
@5 exam
Varun: Headphone jama karna padega kya?
Kabir: Haan, bahar hi.
Varun: Poora saal inme gaane sune hain. Ab khud ke khayaal sunne padenge.

Kabir: Kuch gungunaa raha hai?
Varun: Periodic table. Lori ki dhun pe.
Kabir: Yaad ho gaya?
Varun: Nahi. Neend aa rahi hai.

@5 results
Varun: Sab news sun rahe hain. Maine headphone phir laga liye.
Kabir: Kya chal raha hai?
Varun: Kuch nahi. Battery khatam hai. Bas lagaye hue hoon.

@repeat
Varun: Haan haan, sun raha hoon. Pehli baar kisi ko sach mein sun raha hoon.
```

---

## Railway platform

Opens after the exam, so everyone here is at `@5 results`. The news has reached the platform. Nobody knows Kabir's face except from posters.

### platform:0 · Ritu, going home

Replaces the backpack lines here. Prompt: "Talk to Ritu".

```text
@5 results
Kabir: Ghar jaa rahi ho?
Ritu: Haan. Do saal ka saamaan ek bag mein aa gaya. Bura laga.

Ritu: Yeh Kiranbela wali isi platform se hai na?
Kabir: Haan, board pe likha hai. Platform ek.
Ritu: Do saal options mein se chunne ki aadat hai. Seedha likha ho toh bharosa nahi hota.

Ritu: Tu wahi poster wala hai na?
Kabir: Haan.
Ritu: Mummy ne tera photo bheja tha. Likha tha, “dekho, yeh bhi toh tumhare jaisa hi hai”.
Kabir: Main tumhare jaisa nahi hoon. Tum theek ho.

@repeat
Ritu: Train chhoot gayi toh coaching wale wapas le jaayenge. Please, dekhne de.
```

### platform:1 · Sameer, waiting for his brother

Replaces the shared `student` lines here. Prompt: "Talk to Sameer". His younger brother, 18, arrives today to join coaching.

```text
@5 results
Kabir: Kisi ka wait kar raha hai?
Sameer: Bhai aa raha hai. Coaching join karega.
Kabir: Aaj ki news ke baad bhi?
Sameer: News ke baad seat sasti ho gayi.

Sameer: Tera kaunsa saal hai?
Kabir: Mera ho gaya.
Sameer: Waah. Mere bhai ko do minute samjha dega?
Kabir: Kya samjhaun?
Sameer: Wahi, ki mehnat rang laati hai.
Kabir: …Tu hi bol dena.

@repeat
Sameer: Train late hai, bhai. Tu bhi baith ja, khada hone ka koi fayda nahi.
```

### platform:2 · Constable Pandey

Existing key `police`. Prompt: "Talk to the constable". He keeps people behind the yellow line and opens.

```text
@5 results
Pandey: Peeli patti ke peeche, bhai.
Kabir: Main toh peeche hi hoon, sir.
Pandey: Haan, par chehra aage wala hai. Do kadam aur peeche.

Kabir: Sir, aaj itni police kyun hai?
Pandey: Leak ka mamla hai. Sabko lagta hai chor train se bhaagega.
Kabir: Aur nahi bhaaga toh?
Pandey: Toh yahin kahin khada hoga. Side ho jao, luggage aa raha hai.

Pandey: Kahan jaana hai?
Kabir: Pata nahi, sir.
Pandey: Ticket bina jagah ke nahi milta. Pehle soch lo.

@repeat
Pandey: Teesri baar. Platform ghoomne ki jagah nahi hai. Ghoomna hai toh wahan chaat lagti hai.
```

### platform:3 · Kishan Lal, passenger

**Third mislabelled walker.** The code calls him "vendor" and gives him tea lines, but he is a man pacing beside the train with no tea. New role `walker-passenger`. Prompt: "Talk to the passenger". The existing `platform:shopkeeper` tea lines should be dropped unless a vendor is added.

```text
@5 results
Kishan: Beta, yeh gaadi jaayegi ya khadi rahegi?
Kabir: Board pe saat baje se pehle ka likha hai, uncle.
Kishan: Board toh ummeed hai. Main gaadi ki poochh raha hoon.

Kabir: Uncle, aap andar baith kyun nahi jaate?
Kishan: Main baithta hoon toh gaadi nahi chalti. Chai lene jaata hoon toh nikal jaati hai. Isliye tehal raha hoon.

Kishan: Poore station pe ek hi baat hai, paper leak. Mera beta bhi exam deta tha.
Kabir: Phir?
Kishan: Ab dukaan pe baithta hai. Khush hai. Kisi ko batana mat.

@repeat
Kishan: Haan beta, abhi bhi yahin khadi hai. Tum bhi, main bhi, gaadi bhi.
```

---

## Darpan Samachar studio

Opens after the exam.

### studio:0 · Ramesh, studio watchman

Replaces the generic `guard` lines here. Prompt: "Talk to the watchman". At the door, so he opens.

```text
@5 results
Ramesh: Guest ho ya khabar?
Kabir: Farak kya hai?
Ramesh: Guest ko chai milti hai. Khabar ko mic.

Ramesh: Andar jaana hai toh naam bolo.
Kabir: Kabir.
Ramesh: AIR 1 wala? Seedha jao. Sach bolna ho toh list mein naam likhwana padega.

Kabir: Bhaiya, aaj bahut gaadiyan hain.
Ramesh: Leak ki breaking hai. Pichhle hafte isi gate pe imaandaari ki debate thi. Chaar gaadiyan aayi thi.

@repeat
Ramesh: Andar ya bahar? Yahan beech mein khade rehne wale ko panelist kehte hain.
```

### studio:1 · Nikhil, newsroom intern

Replaces the shared `student` lines here. Prompt: "Talk to the intern". On his phone in the newsroom, typing headlines. Once an aspirant.

```text
@5 results
Nikhil: Jaldi bol, headline deni hai. “Topper ka raaz”. Raaz kya hai?
Kabir: Koi raaz nahi hai.
Nikhil: “Topper ne raaz chhupaya.” Perfect. Thank you.

Kabir: Woh Rao sahab wali khabar kisne check ki?
Nikhil: Check? Hum sabse pehle hain. Sahi wale kal aate hain.

Kabir: Tum bhi coaching mein the?
Nikhil: Do saal. Wahan sikhaya tha pehle sawaal ka jawab socho mat, bas bhar do.
Kabir: Phir yahan?
Nikhil: Yahan wahi kaam salary pe hai.

@repeat
Nikhil: Phir se? Ruk, “Topper baar baar studio aaya” bhi chal jaayega.
```

---

## Places with nobody to add

- **Classroom, hallway, rooftop:** no background people. The `rooftop:student-phone` lines in `src/talk.js` have no matching person.
- **Ira's house:** Ira and Rao are story characters with `talk: false`. No chatter.
- **Studio news scene (`?world=0` only):** the anchor, Rao and the arresting constable in `src/epilogue.js` are performing scripted lines. They should not be chatty; see the wiring note.

### Auto driver (optional)

Nobody can talk to him today: pressing E opens the list of rides. These could replace the English line in `src/rides.js`. He sees a customer, so he speaks first, and the list of places is Kabir's answer.

```text
@1, @2
Auto wala: Kahan, bhaiya? Meter kharab hai. Zubaan theek hai.
Auto wala: Baitho. Student ka rate alag hai. Zyada hai.

@3, @4
Auto wala: Raat ka double lagta hai. Sawaal ka triple.

@5 night
Auto wala: Exam office ki taraf? Is waqt wahan sirf files jaagti hain.

@5 results
Auto wala: AIR 1 ji! Aapse paise nahi lunga. Selfie lunga.
```

`@5 night` only when the exam office is the marked next stop.

---

## How to wire this in

No code was changed for this file.

### Where the code assumes the wrong speaker

| Where | What it assumes now | Needed |
| --- | --- | --- |
| `src/talk.js:104` `talk.start([[label, words[index]]], …)` | The character always speaks first, and it is the only line. Kabir never speaks. | Pass the whole exchange as `[[speaker, text], …]`. `mountTalk` already steps through several lines and shows each name. |
| `src/talk.js:78` `reaction` lines | A guard answers even when Kabir has said nothing, while the prompt says "Get the guard's attention". | Use the mission captions above instead; there is no conversation in a mission. |
| `src/doors.js:43` `i === 1 ? 'Kabir' : …` | Speaker is worked out from the line's position: resident, Kabir, resident. It breaks on any other length, such as Jyoti's four lines. | Store the speaker with each line. Keep the resident first. |
| `src/doors.js` `replies` | Seven doors share one script, in English. Its second repeat asks "Who do you want to meet?" again, as if nothing had happened. | One set per door key, as above. |

### Changes

1. **Data.** Move the blocks into one file such as `src/npc-lines.json`: `{ "street:0": { name, prompt, stages: { "1": [[["Gopi", "…"], ["Kabir", "…"]]] } } }`. The blocks use one fixed shape (`@stage`, blank line between exchanges, `Name: text`), so a short script can convert them. Text after the stage name, such as `after the offer, before the bag`, is a note.
2. **Look up by ID.** In `addCastTalk`, use the `id` it already receives (`street:6`) and drop the fallback to `place + ':' + part.person`. That fallback is the bug: entries 2 and 6 of `casts.street` are both `shopkeeper`, so the walker becomes the chai seller. Add `role` to the three walkers in `src/cast.js`: `street[6]`, `road[2]`, `platform[3]`. An unknown ID should add no prompt, not a shopkeeper's.
3. **Stage.** `addCastTalk` gets only `chapter()`. Pass a `stage()` built in `src/main.js` from `route.chapter`, `initial.ira`, `initial.studied`, `initial.examOver` and `initial.endBeat`. Test in this order: results, exam, `5 night`, 4, 3, 2, 1. The check `chapter() >= 7` in `src/talk.js` never passes in the connected city, which counts to 5.
4. **Missing stage.** If a person has no lines for a stage, use their nearest earlier stage, never a later one. Someone whose first stage is later (the scrap dealer before chapter 3) offers no prompt. At `examOver` with `endBeat` still `results` or `news` (`?world=0` only), offer no prompt, because the news has not broken yet.
5. **Web demo.** It holds the chapter at 2 after the Sunday visit, while the light is already at dusk. Treat `demo && visited` as `@3`; those lines name no locked place as the next stop.
6. **Repeats.** Keep the 60-second counter in `life.talk`, but save the exchange index instead of the line text. Play `@repeat` from the third press, once, then end.
7. **Look and name.** Show `name` in the box and `prompt` on screen. Kabir has no body turned to the camera here, so only the character needs to `engage`.
8. **Doors.** Add the night and results sets by stage. Level, cooldown and the shut door at level 4 stay as they are.
9. **Mission captions.** Add the `@chat`, `@suspicious`, `@lost` and `@caught` sets through `state.line`, in `denLevel` and `officeWorldStory`. Script captions win. Otherwise one caption at a time, at least 8 seconds between chats, and no `@suspicious` line from the same guard twice within 10 seconds. Golu's lines stop once he has left for food.
10. **Studio scene.** Add `talk: false` to the three cast entries in `src/epilogue.js`. Today the news anchor offers to sell things.
11. **Voices.** None of these lines is in `src/voiced-lines.json`. Do not call `playVoice` for them.
12. **Tests.** Every ID in `casts` has lines or `talk: false`; every exchange has a named speaker on each line; no line before `5 results` contains "leak" or "AIR 1".

## Sources

Read for guidance only. No text was copied and nothing was installed.

- [How To Write Video Game Barks](https://howtowriteagame.substack.com/p/how-to-write-video-game-barks): each line answers a trigger, says something and shows the speaker.
- [Adding Life To Worlds With Dialogue Barks](https://gamedeveloper.com/design/adding-life-to-worlds-with-dialogue-barks): start from what the person is doing; let people react to the player's deeds.
- [dialogue-systems skill](https://skills.sh/gamedev-skills/awesome-gamedev-agent-skills/dialogue-systems): keep the lines as data with a small runner. No new library is needed here.
