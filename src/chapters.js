// The five chapters of docs/story/SCRIPT.md, under the English names the game shows. index.html repeats
// them because it draws its title card before any script loads; tests/street.test.js keeps the two in step.
export const CHAPTERS = ['Swipe & Score', "Dad's Home?", 'Just a Bag', "Night at Ira's", 'Earned It!']
export const chapterTitle = number => CHAPTERS[number - 1] ?? ''
