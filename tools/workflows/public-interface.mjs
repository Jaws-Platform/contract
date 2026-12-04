import { readFileSync } from "node:fs";
import { marked } from "marked";

function visibleText(token) {
  if (token.type === "html") return token.text.replace(/<!--[\s\S]*?(?:-->|$)|<[^>]*>/g, "");
  if (token.type === "list") return token.items.map(visibleText).join("\n");
  if (token.type === "table") return [...token.header, ...token.rows.flat()].map(visibleText).join(" ");
  if (token.tokens) return token.tokens.map(visibleText).join("");
  return token.text ?? "";
}

// A heading inside an HCL example or a quoted review is not part of the PR outline.
function section(tokens, depth, title) {
  const start = tokens.findIndex(token =>
    token.type === "heading" && token.depth === depth && visibleText(token) === title);
  if (start === -1) return [];
  const content = tokens.slice(start + 1);
  const end = content.findIndex(token => token.type === "heading" && token.depth <= depth);
  return end === -1 ? content : content.slice(0, end);
}

function answerText(tokens) {
  return tokens.filter(token => token.type !== "heading").map(visibleText).join("\n").trim();
}

function hasAnswer(text) {
  return text !== "" && !/^(?:n\/?a|not applicable|none|todo|tbd|[-.*_\s…]+)[.!]?$/i.test(text);
}

export function checkPublicInterface(body) {
  const review = section(marked.lexer(body ?? ""), 2, "Public interface");
  const headings = ["Before", "After", "Consumer impact"];
  const noChange = "No public interface change.";
  const text = answerText(review);
  if (text.startsWith(noChange)) {
    if (review.some(token => token.type === "heading" && headings.includes(visibleText(token)))) {
      return "Choose one form: a before-and-after comparison or the no-change statement and its reason.";
    }
    if (!hasAnswer(text.slice(noChange.length).trim())) {
      return "After 'No public interface change.', explain why consumers see the same interface.";
    }
    return null;
  }
  for (const title of headings) {
    if (!hasAnswer(answerText(section(review, 3, title)))) {
      return `Complete '### ${title}' under '## Public interface'. For maintenance PRs, write '${noChange}' and explain why.`;
    }
  }
  return null;
}

if (process.argv[1] === import.meta.filename) {
  const event = JSON.parse(readFileSync(process.env.GITHUB_EVENT_PATH, "utf8"));
  const error = checkPublicInterface(event.pull_request.body);
  if (error) {
    console.error(error);
    process.exitCode = 1;
  }
}
