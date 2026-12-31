// Everyone in the game, in the order the Characters screen shows them. No imports: tests and tools read it too.
// person     name for loadPerson in people.js; options are passed to it
// placed     true once this model stands somewhere in the game, false while it waits for the user's approval
// holds      nearest view the model stands up to: 'close' (face fills the frame), 'talk' (dialogue), 'street' (passing by)
export const groups = ['Main cast', 'Opposition', 'People of the city']

export const characters = [
  { person: 'kabir', name: 'Kabir', group: 'Main cast', role: 'Backbencher aspirant, 20. You play him.', where: 'Everywhere', placed: true, holds: 'talk' },
  { person: 'manu', name: 'Manu', group: 'Main cast', role: 'Kabir\u2019s closest friend, 21. Jokes first, notices late.', where: 'On the phone', placed: false, holds: 'close' },
  { person: 'ira', name: 'Ira', group: 'Main cast', role: 'Top-ranked student, 20. Trusts evidence more than people.', where: 'Coaching street, rooftop, her house', placed: true, holds: 'talk' },
  { person: 'ira-father', name: 'Ira\u2019s father', group: 'Main cast', role: 'Works at the exam office.', where: 'Ira\u2019s house', placed: true, holds: 'talk' },

  { person: 'corrupt-guard', name: 'Shamsher', group: 'Opposition', role: 'Trades the office plan for the bag.', where: 'Junkyard', placed: true, holds: 'close' },
  { person: 'office-guard', name: 'Office guard', group: 'Opposition', role: 'Night shift at the exam office.', where: 'Exam office', placed: true, holds: 'street' },
  { person: 'goon-boss', name: 'Lala', group: 'Opposition', role: 'Runs the Bajrangi den.', where: 'Unfinished building', placed: true, holds: 'street' },
  { person: 'goon-hoodie', name: 'Drone', group: 'Opposition', role: 'Keeps the entry register.', where: 'Unfinished building', placed: true, holds: 'close' },
  { person: 'goon-yard', name: 'Golu', group: 'Opposition', role: 'Watches the bag until dinner.', where: 'Unfinished building', placed: true, holds: 'close' },
  { person: 'gate-guard', name: 'Watchman', group: 'Opposition', role: 'Security at the gates.', where: 'Coaching street, news studio', placed: true, holds: 'close' },
  { person: 'constable', name: 'Constable', group: 'Opposition', role: 'On duty at the crossing.', where: 'Station Road, platform', placed: true, holds: 'close' },

  { person: 'student-evening', name: 'Evening batch student', group: 'People of the city', role: 'Margin Coaching Centre.', where: 'Coaching street', placed: true, holds: 'close' },
  { person: 'student-morning', name: 'Morning batch student', group: 'People of the city', role: 'Margin Coaching Centre.', where: 'Classroom, exam hall', placed: true, holds: 'close' },
  { person: 'student-headphones', name: 'Student with headphones', group: 'People of the city', role: 'Has not heard a word all year.', where: 'Rooftop', placed: true, holds: 'close' },
  { person: 'anchor', name: 'News anchor', group: 'People of the city', role: 'Darpan Samachar.', where: 'News studio', placed: false, holds: 'close' },
  { person: 'chaiwala', name: 'Chai seller', group: 'People of the city', role: 'Sells tea, stationery and advice.', where: 'Coaching street, lane', placed: true, holds: 'close' },
  { person: 'uncle', name: 'Uncle', group: 'People of the city', role: 'Out for a walk. Has an opinion.', where: 'Street, station', placed: true, holds: 'close' },
  { person: 'invigilator', name: 'Invigilator', group: 'People of the city', role: 'Has seen every trick twice.', where: 'Exam hall', placed: true, holds: 'close' }
]
