import { Link } from "react-router-dom";
import { Heading } from "../components/ui";

export default function NotFoundPage() {
  return (
    <>
      <Heading title="Page not found" subtitle="That address doesn't match any Code Riddler page." />
      <Link className="button" to="/">
        Go home
      </Link>
    </>
  );
}
