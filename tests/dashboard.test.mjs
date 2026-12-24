import test from "node:test";
import assert from "node:assert/strict";
import {compare, selectRows, csv} from "../ghostrecon/static/model.js";

const item = {
  port: 8000, address: "127.0.0.1", family: "IPv4", scope: "Loopback",
  pid: 23, process: "Example",
};

test("PID changes and reordering shared listeners are ignored", () => {
  const second = {...item, process: "Other"};
  const before = [item, second];
  assert.deepEqual(compare(before, [second, {...item, pid: 30}]), []);
  assert.deepEqual(before, [item, second]);
});

test("records new, removed and renamed owners", () => {
  const before = [item, {...item, port: 8080}];
  const after = [{...item, process: "Another"}, {...item, address: "::1", family: "IPv6"}];
  const changes = compare(before, after);
  assert.deepEqual(changes.map(row => row.change), ["Owner changed", "Removed", "Added"]);
  assert.equal(changes[0].previous, "Example");
});

test("combined filters and numeric sorting", () => {
  const rows = [item, {...item, port: 90}, {...item, family:"IPv6"}, {...item, process:null}];
  const options = {scope:"Loopback", family:"IPv4", search:"eXAm", sort:"port", ascending:true};
  assert.deepEqual(selectRows(rows, options).map(r => r.port), [90,8000]);
  assert.deepEqual(selectRows(rows, {...options,scope:"Specific IP"}), []);
  assert.equal(rows[0].port, 8000);
});

test("CSV quotes fields and escapes formula prefixes", () => {
  assert.equal(csv([{process:'=x,"y"', pid:null}], ["process","pid"]),
               `"process","pid"\r\n"'=x,""y""",""`);
});
