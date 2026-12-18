/** Shows a name with the letters someone searched for picked out. */
export default function Highlighted({ name, search }) {
  const text = search.trim();
  const start = name.toLowerCase().indexOf(text.toLowerCase());
  if (!text || start === -1) return name;
  const end = start + text.length;
  return (
    <>
      {/* Screen readers get the whole name, as the highlight can split a word in two. */}
      <span className="visually-hidden">{name}</span>
      <span aria-hidden="true">
        {name.slice(0, start)}
        <mark>{name.slice(start, end)}</mark>
        {name.slice(end)}
      </span>
    </>
  );
}
