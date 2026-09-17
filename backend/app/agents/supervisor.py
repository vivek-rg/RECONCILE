import time
import uuid
from datetime import datetime
from typing import Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import AuditLog, AuditAction
from app.schemas.agent import (
    WorkflowExecutionRequestSchema,
    WorkflowExecutionResponseSchema,
    AgentStepOutputSchema,
)
from app.agents.data_agent import data_agent
from app.agents.risk_agent import risk_agent
from app.agents.planning_agent import planning_agent
from app.agents.sourcing_agent import sourcing_agent
from app.agents.optimization_agent import optimization_agent
from app.agents.reasoning_agent import reasoning_agent


class SupervisorOrchestrator:
    """
    Supervisor / Orchestrator Agent: Coordinates multi-agent state graph execution:
    Event -> Data Agent -> Risk Agent -> Planning Agent -> Sourcing Agent -> Optimization Agent -> Reasoning Agent
    """

    async def orchestrate(
        self, session: AsyncSession, request: WorkflowExecutionRequestSchema
    ) -> WorkflowExecutionResponseSchema:
        start_time = time.time()
        execution_id = str(uuid.uuid4())
        scenario = request.scenario_type.upper()
        params = request.trigger_parameters
        steps: List[AgentStepOutputSchema] = []

        try:
            # Step 1: Data Agent
            data_step = await data_agent.execute(session, scenario, params)
            steps.append(data_step)
            data_out = data_step.output_payload

            # Step 2: Risk Agent
            risk_step = await risk_agent.execute(session, scenario, data_out, params)
            steps.append(risk_step)
            risk_out = risk_step.output_payload

            # Step 3: Planning Agent
            plan_step = await planning_agent.execute(session, scenario, data_out, params)
            steps.append(plan_step)
            plan_out = plan_step.output_payload

            # Step 4: Sourcing Agent
            source_step = await sourcing_agent.execute(session, scenario, data_out, params)
            steps.append(source_step)
            source_out = source_step.output_payload

            # Step 5: Optimization Agent (Google OR-Tools)
            opt_step = await optimization_agent.execute(session, scenario, data_out, params)
            steps.append(opt_step)
            opt_out = opt_step.output_payload

            # Step 6: Reasoning Agent
            reason_step, reasoning_schema = reasoning_agent.execute(
                scenario, data_out, risk_out, plan_out, source_out, opt_out, params
            )
            steps.append(reason_step)

            total_duration_ms = int((time.time() - start_time) * 1000)

            # Record Audit Trail
            audit = AuditLog(
                id=str(uuid.uuid4()),
                action=AuditAction.EVENT_RECEIVED,
                actor_type="AGENT:Supervisor",
                entity_type="MULTI_AGENT_WORKFLOW",
                entity_id=execution_id,
                summary=f"Completed 7-agent orchestration workflow for {scenario} in {total_duration_ms}ms.",
                metadata_json={"scenario": scenario, "steps_completed": len(steps)},
            )
            session.add(audit)
            await session.commit()

            trigger_summary = f"{scenario} scenario triggered with parameters {params}."

            return WorkflowExecutionResponseSchema(
                execution_id=execution_id,
                scenario_type=scenario,
                status="SUCCESS",
                total_execution_time_ms=total_duration_ms,
                trigger_summary=trigger_summary,
                affected_entities=data_out,
                risk_assessment=risk_out,
                planning_assessment=plan_out,
                sourcing_alternatives=source_out,
                optimization_result=opt_out,
                reasoning=reasoning_schema,
                agent_steps=steps,
                created_at=datetime.utcnow(),
            )

        except Exception as e:
            total_duration_ms = int((time.time() - start_time) * 1000)
            raise RuntimeError(f"Multi-Agent Orchestration failed at step {len(steps) + 1}: {str(e)}")


supervisor_orchestrator = SupervisorOrchestrator()
