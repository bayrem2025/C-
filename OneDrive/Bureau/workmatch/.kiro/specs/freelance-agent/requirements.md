# Requirements Document

## Introduction

A freelance project discovery agent that accepts a user's CV (PDF), analyzes their skills and experience, searches multiple freelance platforms and websites for matching projects, and returns structured results including project details, owner information, and contact data. The agent also generates tailored project proposals by combining the CV content with each job description.

## Glossary

- **Agent**: The AI-powered system that orchestrates CV analysis, project search, and proposal generation
- **CV**: Curriculum Vitae uploaded by the user as a PDF file
- **CV_Parser**: The component responsible for extracting structured data from the uploaded PDF
- **Project_Searcher**: The component responsible for querying freelance platforms and websites for matching projects
- **Proposal_Generator**: The component responsible for creating tailored proposals from CV data and job descriptions
- **Platform**: A freelance marketplace or website (e.g., Upwork, Freelancer, Malt, LinkedIn, etc.)
- **Project**: A freelance job listing found on a platform
- **Owner**: The client or company that posted the freelance project
- **Proposal**: A personalized cover letter or pitch generated for a specific project based on the user's CV

## Requirements

### Requirement 1: CV Upload and Parsing

**User Story:** As a freelancer, I want to upload my CV as a PDF, so that the agent can understand my skills and experience to find relevant projects.

#### Acceptance Criteria

1. WHEN a user uploads a PDF file, THE CV_Parser SHALL extract text content from the PDF
2. WHEN the PDF is parsed, THE CV_Parser SHALL identify and structure key sections including skills, experience, education, and languages
3. IF the uploaded file is not a valid PDF, THEN THE CV_Parser SHALL return a descriptive error message indicating the file format issue
4. IF the PDF is password-protected or unreadable, THEN THE CV_Parser SHALL return a descriptive error message
5. THE CV_Parser SHALL extract a list of technical and soft skills from the CV content

### Requirement 2: Project Search Across Platforms

**User Story:** As a freelancer, I want the agent to search multiple freelance platforms automatically, so that I can discover all available matching projects without visiting each site manually.

#### Acceptance Criteria

1. WHEN a parsed CV is available, THE Project_Searcher SHALL query at least three freelance platforms or job sources for matching projects
2. WHEN querying platforms, THE Project_Searcher SHALL use skills and keywords extracted from the CV to form search queries
3. THE Project_Searcher SHALL return a deduplicated list of projects across all queried platforms
4. WHEN a platform is unavailable or returns an error, THE Project_Searcher SHALL continue searching remaining platforms and report the failed platform
5. WHILE searching, THE Agent SHALL indicate progress to the user

### Requirement 3: Project Result Structure

**User Story:** As a freelancer, I want to see structured project details, so that I can quickly evaluate each opportunity.

#### Acceptance Criteria

1. THE Agent SHALL return for each project: title, description, platform source, posting date, and budget or rate if available
2. THE Agent SHALL return owner information for each project including: owner name, company name if available, and profile URL
3. WHERE contact information is publicly available, THE Agent SHALL return owner contact details such as email or social profile links
4. THE Agent SHALL indicate a relevance score or match level for each project based on CV skills alignment
5. IF no projects are found across all platforms, THEN THE Agent SHALL return a message indicating no matches were found and suggest broadening the search criteria

### Requirement 4: Proposal Generation

**User Story:** As a freelancer, I want the agent to generate a tailored proposal for a selected project, so that I can quickly apply with a personalized pitch.

#### Acceptance Criteria

1. WHEN a user selects a project, THE Proposal_Generator SHALL generate a proposal combining the user's CV data and the project description
2. THE Proposal_Generator SHALL address the specific requirements mentioned in the project description
3. THE Proposal_Generator SHALL highlight relevant skills and experience from the CV that match the project
4. THE Proposal_Generator SHALL produce a proposal in professional written English (or the language of the job posting where detectable)
5. WHEN a proposal is generated, THE Proposal_Generator SHALL return the full proposal text ready to copy or submit
6. IF the project description is too short or lacks detail, THEN THE Proposal_Generator SHALL generate a general proposal based on the CV and available project information

### Requirement 5: Multi-Platform Coverage

**User Story:** As a freelancer, I want the agent to cover as many relevant platforms as possible, so that I don't miss opportunities.

#### Acceptance Criteria

1. THE Project_Searcher SHALL support searching on Upwork
2. THE Project_Searcher SHALL support searching on Freelancer.com
3. THE Project_Searcher SHALL support searching on Malt
4. WHERE additional platforms are configured, THE Project_Searcher SHALL include them in the search
5. THE Agent SHALL clearly label each result with its source platform

### Requirement 6: Result Delivery

**User Story:** As a freelancer, I want results returned in a clear and usable format, so that I can act on them efficiently.

#### Acceptance Criteria

1. THE Agent SHALL return results as a structured list sortable by relevance, date, or budget
2. WHEN results are returned, THE Agent SHALL display a summary count of projects found per platform
3. THE Agent SHALL present each project result with all available fields clearly labeled
4. WHERE a field is unavailable for a project, THE Agent SHALL indicate it as "Not available" rather than omitting it
