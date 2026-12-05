// One SPA navigation only: no contact data in URLs or persistent browser storage.
export type ImportCampaignDraft = {
  name: string;
  contactIds: string[];
  genericGreeting: boolean;
  programs: string[];
};
let draft: ImportCampaignDraft | null = null;
export function prepareImportedCampaign(value: ImportCampaignDraft) {
  draft = { ...value, contactIds: [...new Set(value.contactIds)] };
}
export function takeImportedCampaign() {
  const value = draft;
  draft = null;
  return value;
}
export function peekImportedCampaign() {
  return draft;
}
