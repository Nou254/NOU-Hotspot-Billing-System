/**
 * next-steps — application-specific component.
 *
 * Ordered guidance after a payment or activation, with the current step marked
 * in text so progress is not conveyed by colour alone.
 */

export function NextSteps({
  steps,
}: {
  steps: { title: string; detail: string; done?: boolean }[];
}) {
  return (
    <ol className="cp__issue-list">
      {steps.map((step, index) => (
        <li className="cp__issue" key={step.title}>
          <strong>
            {index + 1}. {step.title}
            {step.done ? " — done" : ""}
          </strong>
          <p>{step.detail}</p>
        </li>
      ))}
    </ol>
  );
}
