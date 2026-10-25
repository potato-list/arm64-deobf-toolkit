import { readdirSync, statSync } from "fs";
import { join } from "path";
import { spawnSync } from "bun";

const root = "/Users/pssp/code/github/frida-ipa-extract/App/EffectCam.app";
const keyword = 'helios';

function walk(dir) {
  const entries = readdirSync(dir);
  for (const entry of entries) {
    const full = join(dir, entry);
    const stat = statSync(full);
    if (stat.isDirectory()) {
      walk(full);
    } else {
      const result = spawnSync(["strings", full], { stdout: "pipe", stderr: "ignore" });
      if (result.stdout) {
        const lines = result.stdout.toString().split("\n");
        let matched = false;
        for (const line of lines) {
          if (line.includes(keyword)) {
            if (!matched) {
              console.log(full);
              matched = true;
            }
            console.log(line);
          }
        }
      }
    }
  }
}

walk(root);