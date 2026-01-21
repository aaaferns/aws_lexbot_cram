 
Prerequisites:
Bucket in s3 created to store project artifacts:
dev: s3://aiesd-lambda-project-artifacts/aiesd-cram-lambda/

lab: s3://dwif-lambda-project-artifacts/dwif-lambda-project/

demo: s3://dwifdemo-lambda-project-artifacts/dwif-lambda-project/

-- Deploying a CRAM BOT from local machine.

dev:
export s3_lambda_zip_path=s3://aiesd-lambda-project-artifacts/aiesd-cram-lambda/

export s3_lambda_zip_path=s3://dwif-lambda-project-artifacts/dwif-lambda-project/

-= demo env path
export s3_lambda_zip_path=s3://dwifdemo-lambda-project-artifacts/dwif-lambda-project/

zip --quiet -r ./cram_lambda.zip cram_lambda.py

aws s3 cp "./cram_lambda.zip" $s3_lambda_zip_path

--demo
aws s3 cp "./cram_lambda.zip" s3://dwifdemo-lambda-project-artifacts/dwif-lambda-project/


-- dev deployment
aws cloudformation deploy --template-file c:\\angelo\\dwif\\gitlab\\dwif-lex-bot-cram\\dwif-adv-cram-bot.yml --stack-name dwif-adv-cram-bot --capabilities CAPABILITY_NAMED_IAM

-- lab deployment
aws cloudformation deploy --template-file c:\\angelo\\dwif\\lab\\dwif-lex-bot-cram\\dwif-adv-cram-bot.yml --stack-name dwif-adv-cram-bot --capabilities CAPABILITY_NAMED_IAM

-- demo deployment.
aws cloudformation deploy --template-file c:\\angelo\\dwif\\lab\\dwif-lex-bot-cram\\dwif-adv-cram-bot_demo.yml --stack-name dwif-adv-cram-bot --capabilities CAPABILITY_NAMED_IAM

aws lambda add-permission --function-name CRAM_lambda --statement-id chatbot-fulfillment --action "lambda:InvokeFunction" --principal "lex.amazonaws.com"

-- NOTE: when testing using Intent, you might have to associate the lambda function to the bot and test there.


This project is setup to be built using codebuild.
in case the cloudformation failed, you will have to delete the cloudformation project if it is in ROLLBACk_STATE.


For  codebuild project make sure that following policies are there to build and deploy to aws:

codebuild-dwif-lexbot-cram-service-role
Note: It could be fine grained that all permissions allowed like below forleast privilege option.
AmazonLexFullAccess
AmazonS3FullAccess
AWSCloudformationFullAccess
awsLambda_FullAccess
IAMFullAccess

