
import Header from "./components/Header";
import QuoteSetup from "./components/QuoteSetup";
import LineItems from "./components/LineItems";
import EmailPreview from "./components/EmailPreview";
import BudgetWhatIf from "./components/BudgetWhatIf";
import MarginInternal from "./components/MarginInternal";
import Validation from "./components/Validation";

export default function App() {
  return (
    <>
      <Header />

      <div className="shell">
        <main>
          <QuoteSetup />
          <LineItems />
          <EmailPreview />
        </main>

        <aside>
          <BudgetWhatIf />
          <MarginInternal />
          <Validation />
        </aside>
      </div>
    </>
  );
}

