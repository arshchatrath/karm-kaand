import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { readProfile, MIN_AGE, GENDERS } from '../website/player-account.js'

test('a profile needs a name and an age of 16 or over, and stores no blank answers', () => {
  assert.deepEqual(readProfile({ name: '  Asha   Rao ', age: '16', gender: '', location: ' ' }).profile, { name: 'Asha Rao', age: 16 })
  assert.deepEqual(readProfile({ name: 'A', age: '20', gender: 'Woman', location: 'Patiala' }).profile, { name: 'A', age: 20, gender: 'Woman', location: 'Patiala' })
  assert.equal(readProfile({ name: 'A', age: '20', gender: '<b>' }).profile.gender, undefined)
  assert.equal(readProfile({ name: ' ', age: '20' }).field, 'name')
  for (const age of ['', '15', '0', '-20', '17.5', '121', 'abc', undefined]) assert.equal(readProfile({ name: 'A', age }).field, 'age', String(age))
})

test('the database rules hold the same age limit and choices as the form', async () => {
  const rules = await readFile(new URL('../firestore.rules', import.meta.url), 'utf8')
  assert.match(rules, new RegExp(`data\\.age >= ${MIN_AGE} `))
  for (const gender of GENDERS) assert.ok(rules.includes(`'${gender}'`))
})
