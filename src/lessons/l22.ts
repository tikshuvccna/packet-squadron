/** Lesson 22: ICMP, ping, TTL and tracert.
 *  From E:\quiz-games\curriculum\lessons\22-icmp-ping-tracert ("שער לרשת" 2.3 pp. 66-68, 88). */
import type { Lesson } from './types';

export const L22: Lesson = {
  id: 'l22',
  title: 'ICMP: ping ו-tracert',
  speaker: 'radio',
  cards: [
    { type: 'text', face: 'static', title: 'סטטיק', lines: [
      'מקור הנחיל מסתתר ביפן. נשלח אליו הודעות, ונקרא את התשובות כדי למצוא איפה הדרך נשברת.'] },
    { type: 'text', title: 'ping', lines: [
      'ping שולח Echo Request, והיעד עונה Echo Reply.', 'זה חלק מפרוטוקול ICMP, והוא בודק תקשורת הלוך וחזור.'] },
    { type: 'text', title: 'מה אומרות התשובות', lines: ['אלה התשובות הנפוצות:'],
      code: 'Reply from ...                 עובד\nRequest timed out              לא חזרה תשובה בזמן\nDestination Host Unreachable   אין דרך ליעד\ncould not find host            השם לא תורגם (DNS)' },
    { type: 'text', title: 'סולם הבדיקה', lines: ['בודקים מהקרוב לרחוק, עד שמשהו נכשל:'],
      code: '1. ping 127.0.0.1     אני עצמי\n2. ping לכתובת שלי    הכרטיס\n3. ping לשער          הרשת המקומית\n4. ping לשרת רחוק     הדרך החוצה\n5. ping לשם אתר       DNS' },
    { type: 'widget', widget: 'ping', title: 'איפה התקלה?', lines: ['בחרו תקלה, ואז בדקו כל שלב בסולם.'] },
    { type: 'check', q: 'ping לשער עובד, אבל ping ל-8.8.8.8 לא. איפה הבעיה?',
      options: ['בכבל של המחשב', 'אחרי השער: נתב או ספק', 'בכרטיס הרשת', 'ב-DNS בלבד'], correct: 1,
      explain: 'הרשת המקומית עובדת, התקלה בדרך החוצה.' },
    { type: 'check', q: 'ping 8.8.8.8 עובד, אבל ping google.com נכשל ב-"could not find host". מה הבעיה?',
      options: ['ה-DNS', 'הכבל', 'השער', 'כרטיס הרשת'], correct: 0, explain: 'יש דרך החוצה, רק התרגום מהשם נכשל.' },
    { type: 'text', title: 'TTL ו-tracert', lines: [
      'כל הודעה יוצאת עם TTL (ב-Windows: 128). כל נתב מוריד 1, וב-0 ההודעה נזרקת.',
      'tracert מנצל את זה כדי להציג את כל הנתבים בדרך. שורה של * * * שאחריה ממשיכים: נתב שלא עונה אבל מעביר.'] },
  ],
  pass: 6,
  quiz: [
    { q: 'לאיזה פרוטוקול שייכת הודעת ping?', options: ['ICMP', 'ARP', 'DHCP', 'HTTP'], correct: 0, explain: 'פרוטוקול הודעות הבקרה.' },
    { q: 'איך נקראת התשובה לפינג?', options: ['Echo Request', 'Echo Reply', 'ARP Reply', 'Time Exceeded'], correct: 1,
      explain: 'בקשה ותשובה.' },
    { q: 'קיבלתם "Request timed out". מה זה אומר?', options: ['הכול תקין', 'השם לא נמצא', 'לא חזרה תשובה בזמן', 'הכבל ארוך מדי'],
      correct: 2, explain: 'אין תקשורת דו-כיוונית.' },
    { q: 'איזו בדיקה באה ראשונה בסולם?', options: ['ping לשער', 'ping 127.0.0.1', 'ping לשם אתר', 'ping לשרת רחוק'], correct: 1,
      explain: 'מתחילים מהמחשב עצמו.' },
    { q: 'הודעה יצאה עם TTL=128 ועברה 10 נתבים. מה ה-TTL עכשיו?', options: ['138', '128', '118', '10'], correct: 2,
      explain: 'כל נתב מוריד 1.' },
    { q: 'מה קורה כשה-TTL מגיע ל-0?', options: ['הנתב זורק את ההודעה', 'היא חוזרת לשולח', 'היא ממשיכה לנצח', 'היא מתחילה מ-128'],
      correct: 0, explain: 'כך הודעה לא מסתובבת לנצח.' },
    { q: 'בשורה 4 של tracert מופיע * * *, והשורות אחריה תקינות. מה זה אומר?',
      options: ['הדרך נשברה שם', 'הנתב הרביעי לא עונה, אבל מעביר', 'היעד כבוי', 'צריך להפעיל מחדש'], correct: 1,
      explain: 'יש נתבים שלא שולחים הודעות ICMP.' },
    { q: 'tracert הציג 6 שורות והאחרונה היא היעד. כמה נתבים בדרך?', options: ['6', '7', '5', '4'], correct: 2,
      explain: 'חמישה נתבים ואז היעד.' },
  ],
};
