import { Link } from "react-router-dom";
import { label } from "../data";

export default function ChallengeCard({ challenge }) {
  return (
    <section>
      <h3>{challenge.title}</h3>
      {challenge.description && <small>{challenge.description}</small>}
      <p>
        {label(challenge.topic)} · {label(challenge.difficulty)}
      </p>
      <div className="between">
        <span />
        <Link className="button" to={`/solve/${challenge.id}`}>
          Start Challenge
        </Link>
      </div>
    </section>
  );
}
