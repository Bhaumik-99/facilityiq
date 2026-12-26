import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api/client";
import type { DashboardSummary, NavTab } from "./types";
import { Layout } from "./components/Layout";
import { DashboardPage } from "./pages/DashboardPage";
import { IngestionPage } from "./pages/IngestionPage";
import { AgentPage } from "./pages/AgentPage";
import { ReviewsPage } from "./pages/ReviewsPage";
import { AlertsPage } from "./pages/AlertsPage";

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<NavTab>("overview");
  const [selectedPeriod, setSelectedPeriod] = useState<string>("2025-12");
  const [selectedSite, setSelectedSite] = useState<string>("All Sites");
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loadingSummary, setLoadingSummary] = useState<boolean>(true);
  const [openAlertsCount, setOpenAlertsCount] = useState<number>(0);
  const [apiOnline, setApiOnline] = useState<boolean>(true);
  const [agentPrefill, setAgentPrefill] = useState<string | null>(null);
  const [focusReviewId, setFocusReviewId] = useState<string | null>(null);
  const [generatingQuickMbr, setGeneratingQuickMbr] = useState<boolean>(false);

  const fetchSummary = useCallback(async (period: string, site: string) => {
    setLoadingSummary(true);
    try {
      const data = await api.getDashboardSummary(period, site);
      setSummary(data);
      setApiOnline(true);
    } catch {
      setApiOnline(false);
    } finally {
      setLoadingSummary(false);
    }
  }, []);

  const fetchOpenAlertsCount = useCallback(async () => {
    try {
      const res = await api.listAlerts();
      const active = res.alerts.filter((a) => a.status === "Open" || a.status === "Escalated").length;
      setOpenAlertsCount(active);
    } catch {
      // handled via apiOnline state
    }
  }, []);

  useEffect(() => {
    fetchSummary(selectedPeriod, selectedSite);
  }, [selectedPeriod, selectedSite, fetchSummary]);

  useEffect(() => {
    fetchOpenAlertsCount();
  }, [fetchOpenAlertsCount]);

  const handleDataCommitted = (affectedPeriods: string[]) => {
    const nextPeriod = affectedPeriods.length > 0 ? affectedPeriods[affectedPeriods.length - 1] : selectedPeriod;
    setSelectedPeriod(nextPeriod);
    fetchSummary(nextPeriod, selectedSite);
    fetchOpenAlertsCount();
  };

  const handleQuickGenerateMbr = async () => {
    setGeneratingQuickMbr(true);
    try {
      const created = await api.generateReview({
        review_type: "MBR",
        period: selectedPeriod,
        site: selectedSite,
      });
      setFocusReviewId(created.review_id);
      setActiveTab("reviews");
    } finally {
      setGeneratingQuickMbr(false);
    }
  };

  const handleResetDemo = async () => {
    await api.resetDemo();
    setSelectedPeriod("2025-12");
    setSelectedSite("All Sites");
    await fetchSummary("2025-12", "All Sites");
    await fetchOpenAlertsCount();
    setActiveTab("overview");
  };

  const periods = summary?.available_periods?.length ? summary.available_periods : ["2025-12"];
  const sites = summary?.available_sites?.length ? summary.available_sites : ["All Sites"];

  return (
    <Layout
      activeTab={activeTab}
      onSelectTab={setActiveTab}
      periods={periods}
      selectedPeriod={selectedPeriod}
      onPeriodChange={setSelectedPeriod}
      sites={sites}
      selectedSite={selectedSite}
      onSiteChange={setSelectedSite}
      openAlertsCount={openAlertsCount}
      apiOnline={apiOnline}
      onQuickGenerateMbr={handleQuickGenerateMbr}
      onResetDemo={handleResetDemo}
      generatingQuickMbr={generatingQuickMbr}
    >
      {activeTab === "overview" && (
        <DashboardPage
          summary={summary}
          loading={loadingSummary}
          selectedSite={selectedSite}
          onNavigateAgent={(prefill) => {
            setAgentPrefill(prefill);
            setActiveTab("agent");
          }}
        />
      )}
      {activeTab === "ingestion" && <IngestionPage onDataCommitted={handleDataCommitted} />}
      {activeTab === "agent" && (
        <AgentPage
          selectedPeriod={selectedPeriod}
          selectedSite={selectedSite}
          initialPrompt={agentPrefill}
          onConsumeInitialPrompt={() => setAgentPrefill(null)}
        />
      )}
      {activeTab === "reviews" && (
        <ReviewsPage
          selectedPeriod={selectedPeriod}
          selectedSite={selectedSite}
          focusReviewId={focusReviewId}
        />
      )}
      {activeTab === "alerts" && (
        <AlertsPage selectedPeriod={selectedPeriod} onAlertsChanged={fetchOpenAlertsCount} />
      )}
    </Layout>
  );
};

export default App;
