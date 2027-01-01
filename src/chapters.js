// The five chapters of docs/story/SCRIPT.md, under the English names the game shows. index.html repeats
// them because it draws its title card before any script loads; tests/street.test.js keeps the two in step.
export const CHAPTERS = ['Swipe & Score', "Dad's Home?", 'Just a Bag', "Night at Ira's", 'Earned It!']
/** A chapter told in parts: the second starts once the exam office is done. */
export const PARTS = { 5: ['Final One', 'Anjaam'] }
export const chapterPart = (number, officeDone) => PARTS[number]?.[Number(Boolean(officeDone))] ?? ''
export const chapterTitle = number => CHAPTERS[number - 1] ?? ''
