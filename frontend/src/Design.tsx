import { Link } from "react-router-dom";
import { Layers2 } from "lucide-react";

export function Wordmark() {
  return (
    <Link className="wordmark" to="/">
      <span>
        <Layers2 size={21} strokeWidth={2.2} />
      </span>
      Enclave
    </Link>
  );
}
