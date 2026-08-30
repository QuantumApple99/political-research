import os
from typing import Literal

from dotenv import load_dotenv
import pandas as pd
from pydantic import BaseModel, Field

load_dotenv()

from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

from .elite_credential import elite_flags


class PriorPoliticalEmployment(BaseModel):
    """A state legislator's paid political/governmental employment before serving in the legislature."""

    employment: str = Field(description=(
        'Quote or closely paraphrase the relevant biography text describing the paid political/governmental '
        'employment. If none is described, exactly "not stated".'
    ))
    flag: Literal["yes", "no", "not stated"] = Field(description=(
        '"yes" if any such employment is stated (any duration counts), "no" if the employment history is '
        'described but contains none, "not stated" only if the biography gives no employment history at all.'
    ))
    duration: str = Field(description=(
        'How long the employment lasted, exactly as the biography states it (e.g. "1968-1972", "six years"). '
        'If the employment is described but no duration is given, exactly "duration not stated". If no such '
        'employment is described at all, exactly "not applicable".'
    ))

DERIVED_COLUMNS = [
    "carnes_category",
    "union_status",
    "education_level",
    "prior_political_employment",
    "prior_staffer_flag",
    "prior_staffer_duration",
    "elite_credential_flag",
    "lobbying_role",
]

CHECKPOINT_PATH = 'checkpoint-dataset.csv'


def main() -> None:
    if os.path.exists(CHECKPOINT_PATH):
        df = pd.read_csv(CHECKPOINT_PATH)
        print(f"Resuming from {CHECKPOINT_PATH}")
    else:
        df = pd.read_csv('/Users/quantumapple/Desktop/Summer Research/Bobby/dataset-builder/primary-dataset.csv')
        for col in DERIVED_COLUMNS:
            df[col] = pd.NA

    bio_prompts = []
        
    #Carnes Category
    bio_prompts.append("""
    Given the bio {biography}, read it, analyze it, and based on your conclusion map it into one of these 6 categories 
    [worker / business owner / professional / lawyer / politics-facilitating career / farmer], make sure you choose one of these and not anything
    outside this list, answer should contain only the name of the category, nothing else
    """)

    #Union Status
    bio_prompts.append("""
    Read the following biography of a state legislator and determine the person's union affiliation.
    Biography: {biography}
    Choose exactly one of: member / official / none stated
    Use "official" only if the biography states the person held a position, office, or leadership role in a union (e.g. president, steward, business agent, organizer).
    Use "member" if union affiliation is stated or clearly indicated but no office or role is given.
    Use "none stated" if the biography does not mention any union affiliation.
    Base your answer only on the text provided. Do not use outside knowledge and do not infer affiliation from the person's occupation, industry, or era.
    Answer with only one of the three labels, nothing else.
    """)

    #Education Level
    bio_prompts.append("""
    Read the following biography of a state legislator and determine the highest level of formal education the person completed.
    Biography: {biography}
    Choose exactly one of: none stated / high school / some college / associate / bachelor's / master's / professional / doctorate
    "professional" covers JD, MD, DDS, DVM and equivalent professional degrees.
    "doctorate" covers PhD, EdD and equivalent research doctorates.
    Report the highest degree stated. Ignore honorary degrees entirely.
    Use "some college" only if attendance is stated without a completed degree.
    Use "none stated" if the biography does not mention education.
    Base your answer only on the text provided. Do not use outside knowledge and do not infer education from the person's occupation or titles.
    Answer with only one of the eight labels, nothing else.
    """)

    #Prior Political Employment (combined: extraction + flag + duration, one structured call)
    bio_prompts.append("""
    Read the following biography of a state legislator and extract any paid employment the person held whose primary function was political or governmental, BEFORE serving in the legislature.
    Biography: {biography}
    This includes: legislative staff (personal or committee), executive-branch political appointments, party organization staff (state or county), and paid campaign staff working on another person's campaign.
    Do NOT include: elected offices the person held, military service, government-relations or lobbying work, or unpaid volunteer roles.
    Base your answer only on the text provided. Do not use outside knowledge and do not infer political employment from party involvement or from the person's occupation.
    """)

    #Elite Credential Flag
    bio_prompts.append("""
    Read the following biography of a state legislator and extract the names of every educational institution the person attended.
    Biography: {biography}
    Include colleges, universities, law schools, and graduate or professional schools. Include an institution even if no degree is stated, and even if the person did not graduate.
    Do NOT include: high schools, military academies attended for service rather than a degree, honorary degree grantors, professional associations, or employers.
    Report institution names exactly as written in the biography. Do not expand abbreviations, correct spellings, or substitute a modern name for a historical one.
    If the biography names more than one institution, separate them with a semicolon.
    If the biography names no educational institution, answer exactly: not stated
    Base your answer only on the text provided. Do not use outside knowledge and do not infer an institution from a degree, title, or profession.
    Answer with only the institution names or "not stated", nothing else.
    """)

    #Lobbying
    bio_prompts.append("""
    Read the following biography of a state legislator and determine whether the person worked in lobbying or government relations before serving in the legislature.
    Biography: {biography}
    Answer "yes" if the biography states the person worked as a lobbyist, legislative agent, or in a government-relations, governmental-affairs, or legislative-liaison role — whether for a firm, corporation, union, trade association, or advocacy organization.
    Answer "no" if the biography describes the person's employment history and it contains no such role.
    Answer "not stated" only if the biography gives no information about the person's employment history at all.
    Do not count: legislative staff positions, party organization staff, campaign staff, or elected office — these are recorded separately.
    Base your answer only on the text provided. Do not use outside knowledge and do not infer lobbying from advocacy, activism, or organizational membership.
    Answer with only "yes", "no", or "not stated", nothing else.
    """)

    done_mask = df[DERIVED_COLUMNS].notna().all(axis=1)
    pending = df.index[~done_mask]
    print(f"{len(pending)} of {len(df)} rows remaining")

    for i in pending:
        biography = df.loc[i, 'bio']

        try:
            for item in range(len(bio_prompts)):
                biography_prompt_template = PromptTemplate(input_variables=['biography'], template=bio_prompts[item])
                llm = ChatOpenAI(model="gpt-5")

                if item==3:
                    chain = biography_prompt_template | llm.with_structured_output(PriorPoliticalEmployment)
                    result = chain.invoke(input={"biography":biography})
                    df.loc[i, "prior_political_employment"] = result.employment
                    df.loc[i, "prior_staffer_flag"] = result.flag
                    df.loc[i, "prior_staffer_duration"] = result.duration
                    continue

                chain = biography_prompt_template | llm
                response = chain.invoke(input={"biography":biography})
                answer = response.content

                if item==0:
                    df.loc[i, "carnes_category"] = answer
                elif item==1:
                    df.loc[i, "union_status"] = answer
                elif item==2:
                    df.loc[i, "education_level"] = answer
                elif item==4:
                    raw_names = [] if answer.strip().lower() == "not stated" else [name.strip() for name in answer.split(";")]
                    is_elite_university, is_elite_law, _unmatched = elite_flags(raw_names)
                    if is_elite_university is None and is_elite_law is None:
                        df.loc[i, "elite_credential_flag"] = "unknown"
                    else:
                        df.loc[i, "elite_credential_flag"] = "yes" if (is_elite_university or is_elite_law) else "no"
                elif item==5:
                    df.loc[i, "lobbying_role"] = answer
        finally:
            df.to_csv(CHECKPOINT_PATH, index=False)

    final_columns = ["name", "party", "bio"] + DERIVED_COLUMNS
    df[final_columns].to_csv('final-dataset.csv', index=False)
    os.remove(CHECKPOINT_PATH)


if __name__ == "__main__":
    main()
