import { formatDistanceToNow } from 'date-fns';

const FORMATS = {
	DATE_SHORT: { dateStyle: 'short' },
	TIME_SHORT: { timeStyle: 'short' },
	DATE_TIME_SHORT: { dateStyle: 'short', timeStyle: 'short' },
	DATE_TIME_LONG:  { dateStyle: 'medium', timeStyle: 'long' },
}

export function formatMDBDateTime(datetime, format) {
	const utcDatetime = datetime.endsWith('Z') ? datetime : `${datetime}Z`;
	const options = FORMATS[format] || FORMATS.DATE_TIME_SHORT;
	return new Intl.DateTimeFormat('en-US', options).format(new Date(utcDatetime));
}

export function formatRelativeTime(datetime) {
	const utcDatetime = datetime.endsWith('Z') ? datetime : `${datetime}Z`;
	return formatDistanceToNow(new Date(utcDatetime), { addSuffix: true });
}
