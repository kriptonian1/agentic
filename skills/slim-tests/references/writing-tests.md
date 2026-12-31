# Writing new tests

Folder, file name, renderer, commands and mocks come from the project (`CLAUDE.md`, its docs, the tests nearby). This page
covers only whether a test is worth writing, and its shape.

## Before writing

1. **Name the bug.** Finish the sentence "this fails when...". If the only answer is "when someone edits this line", skip
   the test: it would repeat the code.
2. **Look for a test to extend.** One more `it.each` row or one more assertion beats a new file with the same setup.
3. **For a bug fix, watch the test fail first.** A test that passes before the fix proves nothing about it.

## A slim test

- One behaviour, named in plain words: `keeps the old address when saving fails`, not `handles error state correctly`.
- Flat. Setup sits in the test or in a small factory, so a reader sees input and result together. Skip nested `describe`
  and shared `let` variables.
- Checks what the user sees or the caller gets, not internal calls or state. An analytics event is an outcome; a private
  helper being called is not.
- Mocks only what Jest can't run or shouldn't wait for: network, native modules, storage, time. Mocking our own code
  tests the mock.
- `it.each` when only the input changes.
- The expected value is written out, not computed the way the code computes it. Otherwise both are wrong together.

```ts
const slot = (over = {}) => ({ startsAt: '10:00', isOpen: true, ...over });

it('offers the first open slot', () => {
  expect(nextSlot([slot({ isOpen: false }), slot({ startsAt: '10:30' })])?.startsAt).toBe('10:30');
});
```

## Skip the test when

- TypeScript already rejects the mistake
- It would check that a library works
- It is about code you just removed. Check that once while editing, then let it go
- Only a device can show it: scroll smoothness, memory, native modules. Check it on a device

`references/criteria.md` has examples of both kinds.
