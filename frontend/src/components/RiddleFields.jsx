import { Button } from "./ui";

const FIELDS = [
  ["code", "Code snippet", { required: true, className: "code" }],
  ["question", "Question", { required: true, maxLength: 500 }],
  ["answers", "Accepted answers (one per line)", { required: true }],
  ["hint", "Hint (optional)", { maxLength: 500 }],
  ["explanation", "Explanation (optional)", { maxLength: 1000 }],
];

// The inputs for one riddle on the Create/Edit form.
export default function RiddleFields({ number, riddle, onChange, onRemove }) {
  return (
    <section>
      <div className="between">
        <h2>Riddle {number}</h2>
        {onRemove && (
          <Button secondary onClick={onRemove}>
            Remove riddle
          </Button>
        )}
      </div>
      <div className="two">
        {FIELDS.map(([key, text, props]) => (
          <label key={key}>
            {text}
            <textarea {...props} value={riddle[key]} onChange={(e) => onChange(key, e.target.value)} />
          </label>
        ))}
      </div>
    </section>
  );
}
