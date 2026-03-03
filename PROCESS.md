Annie’s Magic Numbers - Accelerated 4hrs Sprint Log
I started this task at [13:00] BOL UTC-4 3/1/2026, I'm going to treat this task as in a accelerated 4hrs sprint or iteration, with some coffee and good music.

[13:05] When I face a task that comes in a ticket like this, first I read carefully, take notes if needed.
Notes I took at first read:

Business:
	- Large liquor and spirit distributor.
	- Located in the US.

Functional Requirements:
	- Being able to visualize profits and margins
	- Being able to login to the system
	Question that rise:
	- Should users be able to signup?
	- Is it expected for users to load datasets in the future? 

Non Functional Requirements:
	- Information should be presented in a understandable and easy way.
	- The system should be safe and protected.
	Question that rise:
	- What load we can expect from a large distributor like this?
	- What compliance rules should be cover, strictly about US companies data? 

I will proceed with understanding the data I should present, this step is important so I can understand my domain better and plan my implementation accordingly. 

[13:09] I have already downloaded all files and opened them. I will create a notebook for initial exploration of the data so I can already start creating useful documentation for the team.

At this time, is useful to create a basic structure and architecture for our project. I will go with a layered structure where I have the inward layers: Adapters (controllers), Logic (services) and Repositories (we´ll collect data and give it shape here). Ill leave the web client for later. 

Also, I will create a documentation folder with the notebooks I will create, as the one for the initial exploration. 

And finally a folder with all datasets I was given.

[14:10] I created the notebook exploring all the datasets, their content, and exploring how I can use them to fulfill the requirements for this application. AI has being of help for creating some methods that helped me showing the contents of the datasets.

I now understand which columns will be of help for the processing of the information. 

Generated the gitignore from https://www.toptal.com/developers/gitignore, very helpful.

[14:26] Now I will cover the basic requirements to max the value for our clients. The idea is to implement the repositories, logic and adapters layer in that order. I will create a api in order to allow our system to extend easily in the future as new types of visualizations and new data can always be needed in a evolving business.


[16:10] I finish all api services, I will proceed with some optimizations and move on to the views.

[16:50] Break

[17:00] Im back

[18:00] I finished the views fist version. And also the video for the presentation.
As my journey finishes here. I would plan the next steps to be:
Do a weekly, monthly processing to store results in a db.
Continue caching responses.
Improve security.
Deploy



 

