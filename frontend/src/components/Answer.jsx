const TOOL_LABELS = {
  find_trail: "the list of walks",
  get_trail_facts: "the official walk record",
  get_fire_history: "fire history",
  search_documents: "Parks Victoria advice",
};

function Sentence({ text, sources, marked }) {
  return (
    <>
      <span className={marked ? "unsourced" : undefined}>{text}</span>
      {sources.map((number) => (
        <a key={number} className="cite" href={`#source-${number}`}>
          <span className="visually-hidden">Source </span>
          {number}
        </a>
      ))}
      {marked && <span className="no-source">no source</span>}{" "}
    </>
  );
}

export default function Answer({ answer }) {
  const answered = answer.outcome === "answered";

  return (
    <div className="answer">
      {answer.paragraphs.map((sentences, index) => (
        <p key={index} style={{ "--order": index }}>
          {sentences.map((sentence, position) => (
            <Sentence
              key={position}
              {...sentence}
              marked={answered && sentence.sources.length === 0}
            />
          ))}
        </p>
      ))}

      {answer.sources.length > 0 && (
        <>
          <h3>Sources</h3>
          <ol className="sources">
            {answer.sources.map((source) => (
              <li key={source.number} id={`source-${source.number}`}>
                <details>
                  <summary>{source.title}</summary>
                  {source.quotes.map((quote) => (
                    <blockquote key={quote}>{quote}</blockquote>
                  ))}
                  <a href={source.url}>Open the source</a>
                </details>
              </li>
            ))}
          </ol>
        </>
      )}

      {/* Added by the page and not by the AI, so it is always here. */}
      <p className="check-first">
        <strong>Check before you go:</strong>{" "}
        <a href="https://www.emergency.vic.gov.au">current warnings</a>,{" "}
        <a href="https://www.ffm.vic.gov.au/permits-and-regulations/closures-of-parks-and-forests">
          forest closures
        </a>{" "}
        and the <a href="https://www.bom.gov.au/vic/">weather forecast</a>.
      </p>
      <p className="small">
        Written by AI{answer.tools_used.length > 0 && " after reading "}
        {answer.tools_used.map((tool) => TOOL_LABELS[tool]).join(", ")}. It can make
        mistakes.
      </p>
    </div>
  );
}
