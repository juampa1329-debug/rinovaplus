import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { FollowupRoutes } from "./FollowupRoutes";

const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", () => ({
  ApiError: class ApiError extends Error {},
  useInstitution: () => ({call:mock.call,session:{actions:["crm.write","inbox.write","campaigns.manage"]}}),
  useTask: () => ({busy:false,error:"",success:"",run:async (work:()=>Promise<void>) => {try {await work();} catch { /* Retry is asserted through the preserved intent. */ }}}),
}));
vi.mock("./drafts", () => ({ useDraftGuard: () => undefined }));
const route = {identity_id:"source-1",name:"Caso sintético",account:"Origen 0202",group:"awaiting_reply",target_reasons:["target_route_missing"],active_followups:[]};
const response = {items:[{identity_id:"source-1",signature:"a".repeat(64)}],held:0,read_only:true};
beforeEach(() => mock.call.mockReset());

it("requires an explicit origin and a separate reviewed preparation", async () => {
  mock.call.mockResolvedValueOnce(response).mockResolvedValueOnce({created:[],routes_created:1,held:0});
  render(<FollowupRoutes target="target" routes={[route]} scanning={false} />);
  fireEvent.click(screen.getByText("Preparar rutas del remitente sobre fichas existentes"));
  expect(screen.getByText("Revisar rutas faltantes del remitente")).toBeDisabled();
  fireEvent.click(screen.getByLabelText("Origen 0202"));
  fireEvent.click(screen.getByText("Revisar rutas faltantes del remitente"));
  await screen.findByText(/Rutas claras: 1/);
  expect(mock.call).toHaveBeenCalledTimes(1);
  expect(screen.getByText("Preparar rutas revisadas")).toBeDisabled();
  fireEvent.click(screen.getByLabelText(/Preparar únicamente estas rutas/));
  fireEvent.click(screen.getByText("Preparar rutas revisadas"));
  await screen.findByText(/Preparadas: 1/);
  expect(mock.call.mock.calls[1][2]).toEqual(expect.objectContaining({target:"target",confirmed:true,items:response.items}));
  expect(mock.call.mock.calls.map(v=>v[0])).toEqual(["workspace/followup-routes/review","workspace/followup-routes/prepare"]);
});

it("reuses the same operation when a preparation response is uncertain", async () => {
  mock.call.mockResolvedValueOnce(response).mockRejectedValueOnce(new Error("connection interrupted")).mockResolvedValueOnce({created:[],routes_created:1,held:0});
  render(<FollowupRoutes target="target" routes={[route]} scanning={false} />);
  fireEvent.click(screen.getByText("Preparar rutas del remitente sobre fichas existentes"));
  fireEvent.click(screen.getByLabelText("Origen 0202"));
  fireEvent.click(screen.getByText("Revisar rutas faltantes del remitente"));
  await screen.findByText(/Rutas claras: 1/);
  fireEvent.click(screen.getByLabelText(/Preparar únicamente estas rutas/));
  fireEvent.click(screen.getByText("Preparar rutas revisadas"));
  await waitFor(()=>expect(mock.call).toHaveBeenCalledTimes(2));
  fireEvent.click(await screen.findByText("Continuar preparación de rutas"));
  await screen.findByText(/Preparadas: 1/);
  expect(mock.call.mock.calls[1][2].operation_id).toBe(mock.call.mock.calls[2][2].operation_id);
});

it("counts a stale route as processed and held without claiming it was created", async () => {
  mock.call.mockResolvedValueOnce(response).mockResolvedValueOnce({created:[],routes_created:0,held:1});
  render(<FollowupRoutes target="target" routes={[route]} scanning={false} />);
  fireEvent.click(screen.getByText("Preparar rutas del remitente sobre fichas existentes"));
  fireEvent.click(screen.getByLabelText("Origen 0202"));
  fireEvent.click(screen.getByText("Revisar rutas faltantes del remitente"));
  await screen.findByText(/Rutas claras: 1/);
  fireEvent.click(screen.getByLabelText(/Preparar únicamente estas rutas/));
  fireEvent.click(screen.getByText("Preparar rutas revisadas"));
  await screen.findByText(/Retenidas: 1 · Preparadas: 0 · Procesadas: 1/);
});
