export const epilogue = {
  results: {
    scene: 'street',
    title: 'AIR 1',
    lead: 'Walk through the AIR 1 celebration.',
    lines: [
      ['Results day', 'Margin wale sir', 'Pehle din se pata tha. Admission form gawah hai!', 'Take the garland', [-8, -19]],
      ['Results day', 'Doosre sir', 'Hamara hai! Hamare cooler se paani piya tha!', 'Take another garland', [-5, -17]],
      ['Results day', 'Aunty', 'Beta, banner apna hai? Selfie mein usko bhi lo.', 'Pose for the photo', [-2, -15]],
      ['Results day', 'Manu', 'Marks poochhe the. Reply nahi aaya. Poster se pata chala.', 'Keep walking', [2, -14]],
      ['Phone', 'Papa', 'Scooter ka bura nahi lag raha. Kamaaya hai tune.', 'Hear the sirens', [5, -14]]
    ]
  },
  news: {
    scene: 'studio',
    title: 'Darpan Samachar',
    lead: 'Find out why the police came.',
    cast: [
      { person: 'anchor', at: [-2.9, 4.48], facing: [-2.9, 2.4], obstacle: false, talk: false },
      { person: 'ira-father', at: [1.3, -14.8], facing: [0, -13.65], obstacle: false, talk: false, fromLine: 2 },
      { person: 'guard', appearance: 'constable', at: [2, -14.95], facing: [0, -13.65],
        police: true, obstacle: false, talk: false, fromLine: 2 }
    ],
    lines: [
      ['Breaking news', 'Bhanu Toofani', 'Paper leak. Photocopier ke counter par ek copy zyada.', 'Keep watching', [-2.9, 2]],
      ['Breaking news', 'Bhanu Toofani', 'Register mein ek naam. M. Rao. Raat ek das baje.', 'Go to the studio gate', [-2.9, 2]],
      ['Outside the studio', 'Rao', 'Rao sees Kabir and nods before the police take him away.', 'Look at Rao', [0, -13.65]],
      ['Outside the studio', 'Kabir', 'Sir...', 'Go to Ira’s house', [0, -13.65]]
    ]
  },
  call: {
    scene: 'house',
    title: 'Ira ka phone',
    lead: 'Go to Ira’s door.',
    lines: [
      ['Door closed', 'On the door', 'The mic and repaired mock paper are taped to the door.', 'Read the note', [-2.9, -2.85]],
      ['Door closed', 'Ira’s note', 'Tumhe aata tha.', 'Pick up the call', [-2.9, -2.85]],
      ['Phone', 'Kabir', 'Papa, main abhi baat nahi...', 'Listen', [-2.9, -2.85]],
      ['Phone', 'Ira', 'Main Ira.', 'Listen', [-2.9, -2.85]],
      ['Phone', 'Ira', 'Address poster pe tha. Tumhare Papa ne chai pilayi.', 'Reply', [-2.9, -2.85]],
      ['Phone', 'Kabir', 'Ira, please. Unhe mat batana.', 'Listen', [-2.9, -2.85]],
      ['Phone', 'Ira', 'Ek sach do, ek sach lo. Tum shuru karoge ya main?', 'Hear the speaker click', [-2.9, -2.85]],
      ['Speaker', 'Papa', 'Kabir? Kya baat hai, beta?', ['Papa, maine…', 'Papa, yeh jhooth bol rahi hai.'], [-2.9, -2.85]]
    ]
  }
}

export function mountEndTitle(note = 'KAAND HO GAYA') {
  const title = document.createElement('dialog')
  title.id = 'story-ending'
  title.setAttribute('aria-label', 'To be continued')
  title.innerHTML = '<p></p><h1>TO BE CONTINUED</h1><form method="dialog"><button>Close</button></form>'
  title.firstChild.textContent = note
  title.addEventListener('close', () => title.remove(), { once: true })
  document.body.append(title)
  title.showModal()
  return title
}
