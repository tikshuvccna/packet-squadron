import { L17 } from './l17';
import { L18 } from './l18';
import { L19 } from './l19';
import { L20 } from './l20';
import { L21 } from './l21';
import { L22 } from './l22';

export const LESSONS = { l17: L17, l18: L18, l19: L19, l20: L20, l21: L21, l22: L22 };
export type LessonId = keyof typeof LESSONS;
