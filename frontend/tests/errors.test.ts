// node --test tests/ (from frontend/). ConfirmDialog's error handling: say what failed, but only once.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { toast } from "sonner";

import { withErrorToast } from "../src/lib/errors.ts";

const errors = () => toast.getHistory().filter((t) => "type" in t && t.type === "error").map((t) => ("title" in t ? t.title : undefined));
let seen = 0;
beforeEach(() => {
  seen = errors().length;
});
const newErrors = () => errors().slice(seen);

test("an error nobody showed goes up as a toast with the server's message", async () => {
  await assert.rejects(withErrorToast(() => Promise.reject(new Error("You can't delete a closed request"))));
  assert.deepEqual(newErrors(), ["You can't delete a closed request"]);
});

test("an error the caller already showed isn't shown twice", async () => {
  await assert.rejects(
    withErrorToast(async () => {
      toast.error("Couldn't remove it: still in use");
      throw new Error("still in use");
    }),
  );
  assert.deepEqual(newErrors(), ["Couldn't remove it: still in use"]);
});

test("a rejection without a message gets a plain one", async () => {
  await assert.rejects(withErrorToast(() => Promise.reject(undefined)));
  assert.deepEqual(newErrors(), ["That didn't work. Try again."]);
});

test("success shows nothing and returns the value", async () => {
  assert.equal(await withErrorToast(async () => 7), 7);
  assert.deepEqual(newErrors(), []);
});
