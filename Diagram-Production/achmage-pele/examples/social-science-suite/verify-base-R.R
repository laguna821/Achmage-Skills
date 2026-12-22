args<-commandArgs(trailingOnly=TRUE);p<-args[1];d<-read.csv(file.path(p,'raw','anes96-R.csv'));z<-read.csv(file.path(p,'raw','political-democracy.csv'));stopifnot(nrow(d)==944,nrow(z)==75)
r<-list();put<-function(k,v){r[[k]]<<-as.numeric(v)}
d$party3<-factor(d$party3,levels=c('Democrat','Independent','Republican'))
d$education3<-factor(d$education3,levels=c('High school or less','Some college','Degree or more'))
d$age_band<-cut(d$age,c(17,34,54,100),labels=c('18-34','35-54','55+'))
x<-suppressWarnings(chisq.test(table(d$party3,d$vote),correct=FALSE));put('chi3.stat',x$statistic);put('chi3.p',x$p.value)
x<-t.test(d$age[d$vote==1],d$age[d$vote==0]);put('welch.t',x$statistic);put('welch.df',x$parameter);put('welch.lo',x$conf.int[1]);put('welch.hi',x$conf.int[2])
x<-t.test(d$DoleLR,d$ClinLR,paired=TRUE);put('paired.t',x$statistic);put('paired.lo',x$conf.int[1]);put('paired.hi',x$conf.int[2])
x<-cor.test(d$age,d$TVnews);put('pearson.r',x$estimate);put('pearson.lo',x$conf.int[1]);put('pearson.hi',x$conf.int[2])
hc3<-function(f){X<-model.matrix(f);B<-solve(crossprod(X));U<-resid(f)^2/(1-hatvalues(f))^2;B%*%crossprod(X,X*U)%*%B}
f<-lm(TVnews~age10+educ+logpopul+party3,data=d);put('reg.age',coef(f)['age10']);put('reg.se',sqrt(vcov(f)['age10','age10']));put('reg.hc3se',sqrt(hc3(f)['age10','age10']));put('reg.r2',summary(f)$r.squared)
x<-oneway.test(TVnews~education3,data=d,var.equal=FALSE);put('anova.welchF',x$statistic);put('anova.df2',x$parameter[2]);put('anova.p',x$p.value)
x<-summary(aov(TVnews~education3,data=d))[[1]];put('anova.classicF',x[1,'F value'])
f<-lm(TVnews~party3*age_band,data=d,contrasts=list(party3='contr.sum',age_band='contr.sum'));X<-model.matrix(f);a<-attr(X,'assign');for(rob in c(FALSE,TRUE)){V<-if(rob)hc3(f) else vcov(f);for(k in 1:3){ix<-which(a==k);b<-coef(f)[ix];F<-drop(t(b)%*%solve(V[ix,ix],b))/length(ix);put(paste0('two.',if(rob)'hc3' else 'classic','.',k),F)}}
f<-lm(TVnews~age_c*urban_c+educ+party3,data=d);put('mod.interaction',coef(f)['age_c:urban_c']);put('mod.classicSE',sqrt(vcov(f)['age_c:urban_c','age_c:urban_c']));put('mod.hc3SE',sqrt(hc3(f)['age_c:urban_c','age_c:urban_c']))
write.csv(data.frame(key=names(r),value=unlist(r)),file.path(p,'base-R-results.csv'),row.names=FALSE)
cat(length(r),'independent base-R reference values written\n')
