import Nav from '@/components/landing/Nav';
import Hero from '@/components/landing/Hero';
import { CommunityMap, FinalCta, Footer, HowItWorks, Impact, Insights } from '@/components/landing/Sections';

export default function LandingPage() {
    return (
        <div className="bg-white text-slate-900">
            <Nav />
            <main>
                <Hero />
                <HowItWorks />
                <CommunityMap />
                <Insights />
                <Impact />
                <FinalCta />
            </main>
            <Footer />
        </div>
    );
}
