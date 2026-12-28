import type {Metadata} from 'next';
import {Anek_Bangla, DM_Mono, Figtree, Hind_Siliguri, Instrument_Sans} from 'next/font/google';
import './globals.css';

const display = Instrument_Sans({subsets: ['latin'], weight: ['400', '500'], variable: '--font-display'});
const body = Figtree({subsets: ['latin'], weight: ['400', '500'], variable: '--font-body'});
const mono = DM_Mono({subsets: ['latin'], weight: ['400'], variable: '--font-mono'});
const bnDisplay = Anek_Bangla({subsets: ['bengali', 'latin'], weight: ['400', '500'], variable: '--font-bn-display'});
const bn = Hind_Siliguri({subsets: ['bengali', 'latin'], weight: ['400', '500'], variable: '--font-bn'});

export const metadata: Metadata = {
	title: 'Shruti Natok · শ্রুতি নাটক',
	description: 'Any Bengali story into a directed, full-cast audio drama. Powered by Sarvam AI.',
};

export default function RootLayout({children}: {children: React.ReactNode}) {
	return (
		<html lang="en" className={[display.variable, body.variable, mono.variable, bnDisplay.variable, bn.variable].join(' ')}>
			<body>{children}</body>
		</html>
	);
}
