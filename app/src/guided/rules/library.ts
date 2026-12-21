// The rules that ship with the program. Each is a JSON file made by a script in checks/rules from the library's own
// solves; nothing here comes from another solver. A new rule is added by one line below.
import type { Rule } from "./rule";
import riverAfterCheckThrough from "../../assets/rules/river-bluff-ip-after-check-through.json";
import riverThirdBet from "../../assets/rules/river-third-bet-ip.json";

export const RULES: Rule[] = [riverAfterCheckThrough, riverThirdBet] as unknown as Rule[];
export const ruleById = (id: string) => RULES.find((r) => r.id === id);
