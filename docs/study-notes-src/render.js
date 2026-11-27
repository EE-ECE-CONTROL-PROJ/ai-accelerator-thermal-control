const fs = require('fs');
const katex = require('katex');
const [,, inp, out] = process.argv;
let s = fs.readFileSync(inp, 'utf8');
const opts = { throwOnError: true, output: 'html', strict: false };
// only render inside <body>
const b = s.indexOf('<body>');
let head = s.slice(0, b), body = s.slice(b);
body = body.replace(/\\\[([\s\S]+?)\\\]/g, (_, m) => katex.renderToString(m.replace(/&gt;/g,'>').replace(/&lt;/g,'<'), { ...opts, displayMode: true }));
body = body.replace(/\\\(([\s\S]+?)\\\)/g, (_, m) => katex.renderToString(m.replace(/&gt;/g,'>').replace(/&lt;/g,'<'), { ...opts, displayMode: false }));
fs.writeFileSync(out, head + body);
console.log('rendered', out);
