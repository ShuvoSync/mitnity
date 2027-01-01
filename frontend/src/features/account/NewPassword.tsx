import { Field } from "@/parts/Field";

type Props = { names: [password: string, again: string]; fields: Record<string, string> };

/** Two password fields with the rules of the API (accounts/utils/validators.py). */
export function NewPassword({ names: [password, again], fields }: Props) {
  return (
    <>
      <Field
        label="New password" name={password} type="password" autoComplete="new-password" required minLength={8}
        help="At least 8 characters, with a capital letter, a number and a sign such as ! or ?" error={fields[password]}
      />
      <Field label="New password again" name={again} type="password" autoComplete="new-password" required error={fields[again]} />
    </>
  );
}
