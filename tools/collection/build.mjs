// SPDX-License-Identifier: GPL-3.0-only
import {readFileSync} from "node:fs";
import {assemble,allLessons} from "./collection.mjs";
import {pathToFileURL} from "node:url";
const {fit,wrap} = await import(pathToFileURL(process.argv[2]));
const {courses} = JSON.parse(readFileSync(0,"utf8"));
try {
  process.stdout.write(assemble(fit,allLessons(courses),wrap).bytes);
} catch (e) {
  console.error(e.message);
  process.exitCode = 1;
}
