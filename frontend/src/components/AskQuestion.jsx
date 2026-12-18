import { useState } from "react";

import { useAskQuestion, useAssistant } from "../api.js";
import Answer from "./Answer.jsx";

const EXAMPLES = [
  "What should I know before walking this on Saturday?",
  "Which fires have crossed this walk?",
  "What should I pack?",
];

const PROBLEMS = {
  not_set_up: "The assistant is not switched on yet. Everything else here still works.",
  daily_limit:
    "The assistant has reached its daily limit. It will be back tomorrow. Everything else here still works.",
  visitor_limit:
    "You have asked all your questions for today. You can ask more tomorrow. Everything else here still works.",
  unavailable: "The assistant could not answer just now. Please try again in a minute.",
};

export default function AskQuestion({ trailId }) {
  const [question, setQuestion] = useState("");
  const ask = useAskQuestion(trailId);
  const assistant = useAssistant();

  function submit(text) {
    if (!text.trim() || ask.isPending) return;
    setQuestion(text);
    ask.mutate(text.trim());
  }

  return (
    <section className="ask">
      <form
        onSubmit={(event) => {
          event.preventDefault();
          submit(question);
        }}
      >
        <label htmlFor="question">Ask about this walk</label>
        <textarea
          id="question"
          rows="2"
          maxLength="300"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              submit(question);
            }
          }}
        />
        <button type="submit" disabled={ask.isPending}>
          {ask.isPending ? "Looking…" : "Ask"}
        </button>
      </form>

      {ask.isIdle && (
        <ul className="examples">
          {EXAMPLES.map((example) => (
            <li key={example}>
              <button className="link" onClick={() => submit(example)}>
                {example}
              </button>
            </li>
          ))}
        </ul>
      )}

      <div aria-live="polite">
        {ask.isPending && (
          <p className="note working">
            {assistant.isPending
              ? "The assistant is waking up. This can take a minute, and your question is saved."
              : "Checking the official records. This can take 20 seconds."}
          </p>
        )}
        {ask.isError && (
          <p className="note">{PROBLEMS[ask.error.message] ?? PROBLEMS.unavailable}</p>
        )}
        {ask.data && <Answer answer={ask.data} />}
      </div>
    </section>
  );
}
