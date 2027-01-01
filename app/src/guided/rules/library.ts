// The rules that ship with the program. Each is a JSON file made by a script in checks/rules from the library's own
// solves; nothing here comes from another solver. A new rule is added by two lines below.
import type { Rule } from "./rule";
import riverAfterCheckThrough from "../../assets/rules/river-bluff-ip-after-check-through.json";
import riverThirdBet from "../../assets/rules/river-third-bet-ip.json";
import riverSize from "../../assets/rules/river-size-ip-after-check-through.json";
import riverSizeShort from "../../assets/rules/river-size-short-stack-ip-after-check-through.json";
import riverWhichBluffs from "../../assets/rules/river-which-bluffs-ip-after-check-through.json";
import riverBluffShare from "../../assets/rules/river-bluff-share-ip-after-check-through.json";
import flopBet from "../../assets/rules/flop-bet-ip-checked-to.json";
import flopBetAce from "../../assets/rules/flop-bet-ip-ace-high.json";
import flopBetPaired from "../../assets/rules/flop-bet-ip-paired.json";
import flopFacing from "../../assets/rules/flop-facing-bet-oop.json";
import flopFacingPaired from "../../assets/rules/flop-facing-bet-oop-paired.json";

export const RULES: Rule[] = [riverAfterCheckThrough, riverThirdBet, riverSize, riverSizeShort, riverWhichBluffs, riverBluffShare, flopBet, flopBetAce, flopBetPaired, flopFacing, flopFacingPaired] as unknown as Rule[];
export const ruleById = (id: string) => RULES.find((r) => r.id === id);
